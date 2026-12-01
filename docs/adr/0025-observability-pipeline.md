# 0025. 관측성 구성: OTLP는 Collector로, 로그는 컨테이너 stdout을 Alloy로

- 상태: 승인, 영구 오류의 `mail_send_failed` 설명은 대체됨 ([0039](0039-permanent-mail-rejection.md))
- 날짜: 2026-11-30

## 맥락

- [ADR 0007](0007-observability.md)은 OpenTelemetry와 Grafana 스택을 쓰기로 했지만, 로그를 Loki로 보내는 경로와 fork하는 프로세스에서 계측을 켜는 방법은 정하지 않았습니다.
- web(Gunicorn, 개발은 runserver)과 worker(Celery prefork)는 fork한 자식 프로세스에서 요청과 작업을 처리합니다. BatchSpanProcessor처럼 스레드를 쓰는 구성 요소는 fork 전에 만들면 자식에서 동작하지 않습니다.
- 확인 메일이 선점된 뒤 사라진 경우([ADR 0021](0021-confirmation-mail-recovery.md)의 3번)를 로그로 찾아야 합니다. 컨테이너를 다시 만들면 `docker compose logs`의 기록은 사라집니다.
- 여러 worktree가 각자 스택을 띄웁니다([ADR 0017](0017-parallel-worktrees.md)).

## 결정

**로그**

- 모든 프로세스는 django-structlog로 한 줄짜리 JSON을 stdout에 씁니다. 요청 로그에는 `request_id`가 붙고, Celery 작업 헤더로 넘어가 worker 로그에도 같은 값이 붙습니다. 현재 span이 있으면 `trace_id`, `span_id`를 넣습니다.
- 메일 작업은 `mail_claimed`, `mail_sent`, `mail_send_failed`를 `application_id`, `mail`(confirmation, reminder)과 함께 남깁니다. `mail_send_failed`는 선점을 푼 뒤에 남기므로, 선점 뒤 둘 다 없으면 ADR 0021의 3번입니다. 미발송 재발송 스캔은 다시 큐에 넣은 신청마다 `confirmation_mail_requeued`를 남깁니다. 이메일 같은 개인정보는 로그에 넣지 않습니다.
- Loki로는 Alloy가 Docker API로 같은 compose 프로젝트의 컨테이너 stdout을 읽어 보냅니다. `service` 라벨은 compose 서비스 이름입니다.
- Gunicorn 접근 로그는 끕니다. django-structlog의 `request_finished`가 같은 내용을 JSON으로 남깁니다.

**트레이스와 메트릭**

- 계측은 fork 뒤에 켭니다. web은 `config/wsgi.py`에서(Gunicorn은 기본 설정에서 worker를 fork한 뒤 이 파일을 import합니다), worker는 `worker_process_init`에서 자동 계측(`initialize()`)을 부릅니다. `OTEL_EXPORTER_OTLP_ENDPOINT`가 없으면(테스트, compose 밖 실행) 켜지 않습니다.
- 앱은 OTLP/HTTP로 Collector에 보내고, Collector는 트레이스를 Tempo로, 메트릭을 Prometheus의 OTLP 수신 엔드포인트로 넘깁니다. Prometheus는 앱을 scrape하지 않습니다.
- 도메인 지표는 `applications.created`(저장된 신청만 셉니다)와 `mail.deliveries`(`outcome`이 `sent` 또는 `failed`, 재시도도 한 번씩 셉니다)입니다. 메일 발송은 `send_mail` span으로 남깁니다.
- Prometheus는 exemplar를 저장하고, OTLP 지표의 시작 시각을 값 0인 샘플로 넣습니다(`created-timestamp-zero-ingestion`). 이 샘플이 없으면 프로세스가 새로 뜬 직후의 증가분을 `increase()`가 세지 못합니다.
- 메트릭은 15초마다 내보냅니다.

**Grafana**

- 데이터소스와 대시보드는 `observability/grafana/`에서 프로비저닝합니다. 로그의 `trace_id`는 Tempo로, Tempo의 span은 같은 trace_id가 담긴 로그로, 응답 시간 그래프의 exemplar는 트레이스로 연결합니다.
- 대시보드 `course-enrollment`에는 초당 요청 수, 5xx 에러율, 응답 시간 p95, 신청 건수, 메일 성공·실패, 선점 뒤 발송도 해제도 없는 메일, 에러 로그를 둡니다.
  - 신청 건수와 메일 성공·실패는 `increase(... anchored)`로 셉니다. 기본 `increase()`는 범위 끝까지 외삽해서, 프로세스마다 시작·종료 시각이 다른 두 값이 실제로 같아도 다르게 보입니다.
  - 5xx 에러율은 nginx 접근 로그로 셉니다. Gunicorn이 밀려서 nginx가 돌려준 502·504는 Django에 닿지 않아 앱 메트릭에 남지 않습니다.
  - 에러 로그에는 JSON이 아닌 Gunicorn 자체 로그의 `[ERROR]`, `[CRITICAL]` 줄도 넣습니다.
  - 선점 뒤 미발송 표는 신청마다 시리즈가 하나 생깁니다. Loki 기본 한도(쿼리당 500개)로는 범위 안 신청이 500건을 넘으면 쿼리가 실패해서, 한도를 100000으로 올립니다.
- 로컬 전용이므로 익명 사용자에게 Admin 권한을 주고, 포트는 127.0.0.1에만 엽니다.
- 관측 서비스는 `compose.yml`에 둡니다. 운영 형태(`docker compose -f compose.yml up`)로 부하 테스트를 돌릴 때도 Grafana로 병목을 봐야 하기 때문입니다.
- worktree 포트 규칙에 Grafana(`GRAFANA_PORT`)를 `20000 + 이슈번호 × 10 + 5`로 추가합니다.

**Sentry**

- ADR 0007과 같이 `SENTRY_DSN`이 있을 때만 켭니다(#17).

## 검토한 대안

- **Collector OTLP 로그**: 앱이 OTel 로그 핸들러로 보내면 트레이스 연결이 저절로 됩니다. 하지만 로그 설정 전에 죽은 프로세스의 traceback과 nginx·PostgreSQL 로그를 잡지 못하고, Collector가 멈추면 로그도 잃습니다. Python OTel 로그 SDK는 아직 비공개 모듈(`_logs`)입니다.
- **Promtail**: Grafana가 2026년 3월에 지원을 끝냈습니다.
- **Docker Loki 로깅 드라이버**: 호스트에 플러그인을 설치해야 하고, Loki에 보내지 못하면 컨테이너의 로그 쓰기가 막힐 수 있습니다.
- **`opentelemetry-instrument`로 프로세스를 감싸기**: 코드가 필요 없지만, Gunicorn과 Celery prefork에서는 fork 전에 초기화되어 자식 프로세스에서 span을 내보내지 못합니다.
- **Prometheus가 Collector의 `/metrics`를 scrape**: Collector에 exporter를, Prometheus에 scrape 설정을 더 두어야 합니다.
- **grafana/otel-lgtm 단일 이미지**: 설정할 것이 거의 없지만, 구성 요소를 따로 바꾸거나 운영 구성과 맞춰 보기 어렵습니다.

## 결과

- 한 신청을 `request_id`나 `trace_id`로 API 요청부터 메일 발송까지 찾을 수 있고, 선점 뒤 미발송은 대시보드 표로 보입니다.
- 컨테이너가 6개(otel-collector, prometheus, tempo, loki, alloy, grafana) 늘어납니다. 볼륨을 두지 않아서 `make down`을 하면 관측 데이터가 사라집니다.
- worker가 강제로 죽으면 마지막 내보내기 뒤에 쌓인 메트릭과 span은 사라집니다. 로그는 stdout에 남습니다.
- Alloy가 Docker 소켓을 읽습니다. 로컬 전용 구성이고, AWS에서는 플랫폼의 로그 수집(CloudWatch 등)이 stdout을 가져가므로 앱은 바꾸지 않습니다.
