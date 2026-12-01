# 0050. Gunicorn: gthread worker, worker 수는 `WEB_CONCURRENCY`, fork 뒤 앱 로드

- 상태: 승인
- 날짜: 2026-12-01

## 맥락

- 운영 형태의 web은 Gunicorn 기본값인 sync worker 1개로 떠서 요청을 한 번에 하나만 처리했습니다. #18 부하 테스트에서 신청 처리량은 초당 약 190건에서 멈췄고, 나머지 요청은 소켓 대기열에서 기다렸습니다(#57).
- 신청 한 건을 처리하는 4.6ms 가운데 DB와 Redis는 1ms가 안 되고 나머지는 Python 처리입니다. 교육 조회도 캐시에서 응답해 대부분 Python 처리입니다.
- sync worker는 keep-alive 연결을 유지하지 않습니다. Nginx는 요청마다 web에 새 연결을 열었고, 초당 약 1000요청에서 임시 포트가 바닥나 502를 돌려줬습니다(#58).
- OpenTelemetry는 Gunicorn이 worker를 fork한 뒤 `config/wsgi.py`를 import할 때 켭니다([ADR 0025](0025-observability-pipeline.md)).

## 결정

- worker 종류는 `gthread`이고, worker마다 스레드 4개를 둡니다. 쉬는 keep-alive 연결은 스레드를 차지하지 않고 worker의 poller에서 기다립니다.
- worker 수는 Gunicorn이 읽는 표준 환경변수 `WEB_CONCURRENCY`로 정합니다. compose의 기본값은 4이고 `.env`나 셸에서 바꿉니다. 처리가 대부분 Python이라 GIL 때문에 스레드를 늘려도 처리량은 조금만 늘므로, 실행 환경의 vCPU 수에 맞춰 worker 수를 정합니다. compose 밖에서 이미지를 띄우는 배포 설정(#20)도 이 값을 정해야 하고, 정하지 않으면 Gunicorn 기본값인 worker 1개로 뜹니다.
- keep-alive 대기 시간은 75초입니다. 앞단 프록시가 쉬는 연결을 닫는 시간(Nginx upstream 기본 60초, AWS ALB 기본 60초)보다 길어야, Gunicorn이 먼저 닫은 연결에 프록시가 요청을 보내 502가 나는 일이 없습니다.
- `--preload`는 쓰지 않습니다. 앱은 worker마다 fork 뒤에 불러오고, 계측도 그때 켭니다.
- Nginx는 web으로 가는 연결을 재사용합니다. upstream에 `keepalive 32`(Nginx worker 프로세스마다 남겨 둘 쉬는 연결 수)를 두고, `proxy_http_version 1.1`과 빈 `Connection` 헤더로 보냅니다.

## 검토한 대안

- **sync worker 수만 늘리기**: 처리량은 늘지만 keep-alive를 지원하지 않아 #58이 그대로 남습니다.
- **gevent**: 표준 라이브러리를 monkey patch해야 하고 psycopg, redis-py, OpenTelemetry가 그 위에서 도는지 따로 확인해야 합니다. 요청이 I/O를 거의 기다리지 않아 얻는 것도 적습니다.
- **ASGI(Uvicorn worker)**: 뷰와 DRF가 동기라 이득이 없고, 계측과 실행 방식을 함께 바꿔야 합니다.
- **CPU 수로 worker 수 계산(`2 × 코어 + 1`)**: Gunicorn 문서의 시작값이지만, 컨테이너 안의 `os.cpu_count()`는 CPU 제한이 아니라 호스트나 VM의 CPU 수를 돌려줘서 worker가 너무 많이 뜰 수 있습니다.
- **`gunicorn.conf.py`**: 설정을 한곳에 모을 수 있지만, 바꿀 수 있어야 하는 값이 worker 수 하나이고 그것은 `WEB_CONCURRENCY`로 충분합니다.
- **이미지(`Dockerfile`의 `ENV`)에 기본값 두기**: compose가 값 없이 넘기는 변수(`WEB_CONCURRENCY:`)는 셸과 `.env`에 값이 없으면 컨테이너에서 이미지의 값까지 지웁니다. 기본값을 이미지와 compose 두 곳에 두지 않으려고 compose에만 둡니다.
- **커널의 임시 포트 범위와 TIME_WAIT 재사용 조정**: 연결을 계속 새로 여는 비용은 그대로 남고, 호스트 sysctl은 Docker VM이나 배포 환경마다 따로 정해야 합니다.
- **`--preload`**: worker끼리 메모리를 나눠 써서 줄고 뜨는 시간도 짧아지지만, 앱과 계측이 fork 전에 초기화되어 ADR 0025의 순서가 깨집니다.

## 결과

- DB 연결은 web에서 최대 `WEB_CONCURRENCY × 4`개입니다. `CONN_MAX_AGE`가 60초라 스레드마다 연결을 유지합니다. `WEB_CONCURRENCY`를 올릴 때는 Celery worker의 연결과 합쳐 PostgreSQL의 `max_connections`(기본 100)를 넘지 않는지 봅니다.
- worker마다 메트릭을 따로 내보내고, OpenTelemetry SDK가 프로세스마다 `service.instance.id`를 만들어 Prometheus에서 `instance`가 다른 시리즈가 됩니다. 대시보드는 `sum`으로 합쳐 봅니다.
- 로컬 부하 테스트는 web, db, Celery worker, k6가 같은 Docker VM의 CPU를 나눠 쓰므로, 그 결과로 운영의 worker 수를 정하지 않습니다.
