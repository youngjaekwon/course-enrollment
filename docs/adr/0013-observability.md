# 0013. 관측성 구성

- 상태: 승인
- 날짜: 2026-12-02

## 맥락

- 메일 발송 실패, 느린 요청, 오류를 추적해야 합니다. web과 Celery worker는 서로 다른 프로세스라서, web만 계측하면 메일 작업의 지표와 로그가 빠집니다.
- 로컬에서는 Grafana 스택으로 확인하지만, AWS에서는 다른 백엔드로 보낼 수 있어야 합니다. 앱 코드가 특정 수집 백엔드에 묶이면 안 됩니다.
- web(Gunicorn, 개발은 runserver)과 worker(Celery prefork)는 fork한 자식 프로세스에서 요청과 작업을 처리합니다. BatchSpanProcessor처럼 스레드를 쓰는 구성 요소는 fork 전에 만들면 자식 프로세스에서 동작하지 않습니다.
- 컨테이너를 다시 만들면 `docker compose logs`의 기록이 사라집니다. 메일 유실 같은 문제는 나중에 로그로 찾아야 합니다.
- OpenTelemetry의 기본 히스토그램 구간 경계(0, 5, 10, 25 …)는 밀리초 지표에 맞춘 값입니다. 초 단위인 Celery 작업 실행 시간에 쓰면 5초 안에 끝나는 작업이 모두 첫 구간에 들어가고, p95가 실제 시간과 상관없이 4.75초로 계산됩니다. 구간 경계는 MeterProvider를 만들 때 View로만 정할 수 있는데, 자동 계측은 View를 받지 않습니다.

## 결정

### 로그

- 모든 프로세스는 django-structlog로 한 줄짜리 JSON 로그를 stdout에 씁니다.
- 요청 로그에는 `request_id`를 붙입니다. 이 값은 Celery 작업 헤더로 전달되어 worker 로그에도 붙습니다. 현재 span이 있으면 `trace_id`와 `span_id`도 넣습니다.
- Alloy가 Docker API로 같은 compose 프로젝트의 컨테이너 stdout을 읽어 Loki로 보냅니다. `service` 라벨은 compose 서비스 이름입니다.
- Gunicorn 접근 로그는 끕니다. django-structlog의 `request_finished` 로그가 같은 내용을 JSON으로 남깁니다.

### 트레이스와 메트릭

- 계측은 OpenTelemetry로 합니다. 앱은 OTLP/HTTP로 OTel Collector에 보내고, Collector는 트레이스를 Tempo로, 메트릭을 Prometheus의 OTLP 수신 엔드포인트로 전달합니다. Prometheus는 앱을 scrape하지 않습니다.
- 계측은 fork 뒤에 시작합니다. web은 Gunicorn이 worker를 fork한 뒤 import하는 `config/wsgi.py`에서, Celery worker는 `worker_process_init` 시그널에서 시작합니다. `OTEL_EXPORTER_OTLP_ENDPOINT`가 없으면(테스트, compose 밖 실행) 계측하지 않습니다.
- Django와 Celery는 자동 계측에서 빼고 직접 계측합니다. Django는 개인정보를 마스킹하는 hook을 넘기기 위해서이고([관측 데이터의 개인정보](0014-personal-data-in-telemetry.md)), Celery는 작업 실행 시간 히스토그램의 구간 경계를 정하기 위해서입니다.
- Celery 계측에는 구간 경계 View를 붙인 MeterProvider를 따로 전달합니다. 구간 경계는 OpenTelemetry 의미 규약이 초 단위 HTTP 시간에 권장하는 값(0.005~10초)에, 수 초가 걸리는 Sheets 내보내기를 위한 30초와 60초를 더한 값입니다. 이 MeterProvider도 자동 계측과 같은 환경변수로 resource와 OTLP 내보내기를 설정합니다.
- 도메인 지표는 저장된 신청 수(`applications.created`)와 메일 발송 결과(`mail.deliveries`)입니다. 메일 발송 결과의 `outcome`은 `sent` 또는 `failed`이고, 재시도도 한 번씩 셉니다. 메일 발송은 `send_mail` span으로 남깁니다.
- 메트릭은 15초마다 내보냅니다.
- Prometheus는 exemplar를 저장합니다. 또 OTLP 지표의 시작 시각을 값이 0인 샘플로 넣습니다(`created-timestamp-zero-ingestion`). 이 샘플이 없으면 프로세스가 시작된 직후의 증가분을 `increase()`가 세지 못합니다.

### Grafana

- 데이터소스와 대시보드는 `observability/grafana/`에서 프로비저닝합니다. 로그의 `trace_id`에서 Tempo 트레이스로, Tempo의 span에서 같은 `trace_id`의 로그로, 응답 시간 그래프의 exemplar에서 트레이스로 이동할 수 있습니다.
- `course-enrollment` 대시보드에는 초당 요청 수, 5xx 오류율, 응답 시간 p95, 신청 건수, 메일 성공·실패, 선점 뒤 발송되지 않은 메일([메일 발송과 복구](0027-mail-delivery.md)), 오류 로그를 둡니다.
  - 신청 건수와 메일 성공·실패는 `increase(... anchored)`로 셉니다. 기본 `increase()`는 범위 끝까지 외삽하므로, 프로세스마다 시작·종료 시각이 다르면 실제로 같은 값도 다르게 보입니다.
  - 5xx 오류율은 Nginx 접근 로그로 셉니다. Gunicorn이 처리하지 못해 Nginx가 반환한 502·504는 Django에 도달하지 않아 앱 메트릭에 남지 않습니다.
  - 오류 로그에는 JSON이 아닌 Gunicorn 자체 로그의 `[ERROR]`, `[CRITICAL]` 줄도 포함합니다.
  - 선점 뒤 미발송 표는 신청마다 시리즈가 하나씩 생깁니다. Loki 기본 한도(쿼리당 시리즈 500개)로는 범위 안 신청이 500건을 넘으면 쿼리가 실패하므로, 한도를 100000으로 올립니다.
- 로컬 전용이므로 익명 사용자에게 Admin 권한을 주고, 포트는 127.0.0.1에만 엽니다.
- 관측 서비스는 `compose.yml`에 둡니다. 운영 형태로 부하 테스트를 할 때도 Grafana로 병목을 확인해야 하기 때문입니다.

### Sentry

- `SENTRY_DSN`이 있을 때만 오류를 sentry.io로 보냅니다. Sentry 서버는 compose에 두지 않습니다. compose에서 이 값을 비워 둘 수 있는 이유는 [설정과 비밀값](0007-settings-and-secrets.md)에 있습니다.
- `local`과 `production` settings의 끝에서 Sentry를 시작합니다. Sentry의 Django 가이드가 권하는 위치이고, web, Celery worker, beat가 같은 설정으로 시작합니다. Celery worker는 자식 프로세스를 만들기 전에 settings를 읽으므로 Celery 작업의 오류도 수집됩니다.
- `environment`에는 settings 이름(`local`, `production`)을 넣어 개발 스택과 운영의 이벤트를 구분합니다.
- `test` settings에서는 시작하지 않습니다. `.env`에 DSN이 있어도 테스트는 Sentry로 보내지 않습니다. Sentry 동작을 확인하는 테스트만 가짜 DSN으로 시작하고, 전송 직전에 이벤트를 가로챕니다.
- 트레이스는 OpenTelemetry가 맡으므로 Sentry 트레이싱은 켜지 않고 오류만 보냅니다.
- 개인정보를 보내지 않는 설정은 [관측 데이터의 개인정보](0014-personal-data-in-telemetry.md)에 있습니다.

## 검토한 대안

- **django-prometheus로 `/metrics` 노출**: web 지표만 수집되고, worker 지표는 따로 노출해야 합니다.
- **로그만 남기기**: 요청이 어디서 느려졌는지 추적할 수 없습니다.
- **관리형 서비스(Datadog 등)만 사용**: 로컬에서 재현할 수 없고 비용이 듭니다.
- **Collector로 OTLP 로그 전송**: 앱이 OTel 로그 핸들러로 보내면 트레이스와 자동으로 연결됩니다. 하지만 로그 설정 전에 종료된 프로세스의 traceback과 Nginx·PostgreSQL 로그를 수집하지 못하고, Collector가 멈추면 로그도 잃습니다. Python OTel 로그 SDK도 비공개 모듈(`_logs`)에 있습니다.
- **Promtail**: Grafana가 2026년 3월에 지원을 종료했습니다.
- **Docker Loki 로깅 드라이버**: 호스트에 플러그인을 설치해야 하고, Loki에 보내지 못하면 컨테이너의 로그 쓰기가 막힐 수 있습니다.
- **`opentelemetry-instrument`로 프로세스 실행**: 코드가 필요 없습니다. 하지만 Gunicorn과 Celery prefork에서는 fork 전에 초기화되어 자식 프로세스가 span을 내보내지 못합니다.
- **Prometheus가 Collector의 `/metrics`를 scrape**: Collector에 exporter를, Prometheus에 scrape 설정을 추가해야 합니다.
- **grafana/otel-lgtm 단일 이미지**: 설정할 것이 거의 없습니다. 하지만 구성 요소를 따로 바꾸거나 운영 구성과 맞춰 보기 어렵습니다.
- **View를 붙인 전역 MeterProvider를 자동 계측보다 먼저 등록**: MeterProvider가 하나로 끝납니다. 하지만 자동 계측이 다시 등록하려다 실패하면서 프로세스마다 경고 로그를 남기고, 자동 계측이 만든 MeterProvider는 쓰이지 않은 채 남습니다.
- **선언형 설정(`OTEL_CONFIG_FILE`)**: 파일에 View를 적을 수 있습니다. 하지만 실험 단계인 별도 패키지가 필요하고, compose의 `OTEL_*` 환경변수를 모두 파일로 옮겨야 합니다.
- **지수 히스토그램**: 구간이 값에 맞춰 늘어납니다. 하지만 모든 히스토그램이 Prometheus native histogram으로 바뀌어, 요청 시간 대시보드의 `_bucket` 쿼리를 모두 다시 써야 합니다.
- **entry point로 configurator 등록**: 자동 계측의 공식 확장 방법입니다. 하지만 프로젝트를 패키지로 설치해야 하고, configurator도 View를 받지 않습니다.
- **Sentry를 `production`에서만 시작**: 개발 중 오류가 섞이지 않습니다. 하지만 DSN을 넣어도 개발 스택에서는 동작하지 않아, 연동을 확인하려면 운영 형태로 실행해야 합니다.
- **Sentry를 `wsgi.py`와 Celery 시그널에서 시작**: test settings와 상관없이 테스트에서 꺼집니다. 하지만 Celery 작업을 감싸려면 OpenTelemetry를 시작하는 시그널과 다른 시그널(`celeryd_init`)을 하나 더 써야 합니다.

## 결과

- 신청 하나를 `request_id`나 `trace_id`로 API 요청부터 메일 발송까지 추적할 수 있습니다.
- 관측용 컨테이너가 6개(otel-collector, prometheus, tempo, loki, alloy, grafana) 늘어납니다. 볼륨을 두지 않으므로 `make down`을 하면 관측 데이터가 사라집니다.
- worker가 강제로 종료되면 마지막으로 내보낸 뒤 쌓인 메트릭과 span은 사라집니다. 로그는 stdout에 남습니다.
- Alloy가 Docker 소켓을 읽습니다. 로컬 전용 구성입니다. AWS에서는 CloudWatch Logs가 stdout을 수집하므로 앱은 바뀌지 않습니다.
- Celery용 MeterProvider 때문에 프로세스마다 메트릭을 내보내는 스레드가 하나 더 생깁니다.
- 60초를 넘는 작업은 실행 시간 히스토그램의 마지막 구간에 모입니다.
- Django와 Celery를 직접 계측하므로, OpenTelemetry 자동 계측 설정으로 두 계측의 옵션을 바꿀 수 없습니다. upstream Celery 계측이 구간 경계를 권고값으로 제공하면 Celery는 자동 계측으로 되돌릴 수 있습니다.
- 관리 명령(`migrate`, `check` 등)도 settings를 읽으므로 DSN이 있으면 Sentry가 시작됩니다. 오류가 나지 않으면 보내는 데이터는 없습니다.
