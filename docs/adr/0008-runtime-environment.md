# 0008. 실행 환경

- 상태: 승인
- 날짜: 2026-12-01

## 맥락

- 로컬, CI, 운영이 같은 버전과 같은 구성으로 실행되어야 합니다.
- 프록시 헤더, HTTPS 리다이렉트, 정적 파일 서빙은 runserver로 확인할 수 없습니다. 운영과 같은 형태(리버스 프록시 → WSGI 서버)를 로컬에서도 실행할 수 있어야 합니다.
- 운영에서는 ALB가 TLS를 종료합니다. production settings는 HTTPS 리다이렉트, secure 쿠키, HSTS(1년, 하위 도메인 포함)를 켭니다. 로컬에는 ALB가 없어서 운영 형태를 브라우저로 열면 https로 리다이렉트된 뒤 접속이 끊깁니다.
- 프로젝트를 검토하는 사람이 운영 형태를 실행해 그대로 써 볼 수 있어야 합니다.
- 신청 한 건의 처리 시간 4.6ms 가운데 DB와 Redis는 1ms가 안 되고 나머지는 Python 처리입니다. Gunicorn 기본값(sync worker 1개)으로는 신청이 초당 약 190건에서 멈췄습니다. sync worker는 keep-alive 연결을 유지하지 않아, 초당 약 1,000요청에서 Nginx의 임시 포트가 바닥나 502가 났습니다.

## 결정

### 도구 버전

- Python 버전은 `.python-version`(3.14)과 `pyproject.toml`의 `requires-python`에 둡니다.
- 의존성은 uv로 관리하고 `uv.lock`을 커밋합니다.

### 컨테이너 구성

| 서비스 | 역할 |
|---|---|
| caddy | 운영 형태에서만 실행. ALB 역할을 맡아 TLS를 종료합니다. |
| nginx | 리버스 프록시, `/static/` 서빙 |
| web | Gunicorn과 Django(production 설정) |
| release | 배포 전 한 번 실행: `migrate`, `collectstatic` |
| db | PostgreSQL 18 |
| redis | 캐시, Celery 브로커 |

- worker와 beat는 [비동기 작업](0009-async-tasks.md), s3는 [파일 저장소](0010-file-storage.md), 관측 서비스는 [관측성 구성](0013-observability.md)에 있습니다.
- `compose.yml`은 운영 형태입니다. `compose.override.yml`은 `docker compose up`을 실행하면 자동으로 합쳐져 개발 스택(local 설정, runserver, `src/` 마운트, DB·Redis 포트 공개)이 됩니다. 운영 형태만 실행할 때는 `docker compose -f compose.yml up`을 씁니다.
- `release`가 끝나야 `web`이 시작되고, `web` 헬스체크(`/healthz`)가 통과해야 `nginx`가 시작됩니다.
- 정적 파일은 `release`가 `static` 볼륨에 모으고, Nginx가 읽기 전용으로 마운트합니다.
- 이미지는 `python:3.14-slim`에 uv로 의존성만 설치하고, 비루트 사용자로 실행합니다.

### Nginx

- Nginx는 받은 `X-Forwarded-Proto`를 그대로 Gunicorn에 전달합니다. 헤더가 없으면 Django가 https로 리다이렉트합니다.
- 클라이언트 IP를 다루는 방식은 [요청 횟수 제한과 클라이언트 IP](0024-request-limits-and-client-ip.md)에 있습니다.

### Gunicorn

- worker 종류는 `gthread`이고, worker마다 스레드 4개를 둡니다. 요청이 없는 keep-alive 연결은 스레드를 차지하지 않고 worker의 poller에서 기다립니다.
- worker 수는 Gunicorn의 표준 환경변수 `WEB_CONCURRENCY`로 정합니다. compose 기본값은 4입니다. 처리가 대부분 Python이라 GIL 때문에 스레드를 늘려도 처리량이 조금만 늘므로, 실행 환경의 vCPU 수에 맞춥니다.
- keep-alive 대기 시간은 75초입니다. 앞단 프록시가 유휴 연결을 닫는 시간(Nginx upstream 60초, ALB 60초)보다 길어야, Gunicorn이 먼저 닫은 연결로 프록시가 요청을 보내 502가 나는 일이 없습니다.
- `--preload`는 쓰지 않습니다. 앱은 worker를 fork한 뒤 불러오고, OpenTelemetry 계측도 그때 켭니다.
- Nginx는 web으로 가는 연결을 재사용합니다. upstream에 `keepalive 32`를 두고, HTTP/1.1과 빈 `Connection` 헤더로 보냅니다.

### 운영 형태의 로컬 TLS

- 운영 형태에서는 Caddy가 ALB 역할을 맡아 TLS를 종료합니다. `HTTP_PORT`를 https로 받아 Nginx로 전달하고, `X-Forwarded-Proto`와 `X-Forwarded-For`를 넣습니다. S3 포트도 Caddy가 https로 받아 S3로 전달합니다.
- Nginx와 production settings는 운영과 같게 둡니다.
- 인증서는 Caddy의 내장 로컬 CA로 발급하고, CA는 `caddy-data` 볼륨에 둡니다. 브라우저 경고는 처음 한 번만 넘기면 됩니다.
- 운영 형태 주소는 `https://127.0.0.1:<HTTP_PORT>/`입니다. 브라우저는 HSTS를 포트와 상관없이 호스트 단위로 기억하므로, `localhost`로 열면 같은 기기의 `http://localhost` 개발 스택까지 https로 강제될 수 있습니다. IP 주소는 HSTS 대상이 아닙니다(RFC 6797).
- IP 주소로 접속하면 SNI가 없으므로 Caddy의 `default_sni`로 인증서를 고릅니다.
- 개발 스택은 Caddy를 끄고, Nginx가 `HTTP_PORT`를 http로 받습니다. 두 형태가 같은 포트 번호를 쓰므로 포트를 새로 배정하지 않습니다.

## 검토한 대안

- **WhiteNoise로 정적 파일 서빙**: Nginx가 이미 앞에 있으므로 정적 파일도 Nginx가 맡습니다.
- **web 시작 시 migrate 실행**: web을 여러 개 실행하면 마이그레이션이 동시에 돌 수 있습니다. 별도 `release` 단계가 운영 배포 흐름과 맞습니다.
- **이미지 빌드 시 collectstatic**: settings를 불러오려면 빌드 시점에 비밀값이 필요합니다.
- **Nginx가 `X-Forwarded-Proto`를 자기 접속의 scheme으로 덮어쓰기**: 처음 방식입니다. 클라이언트가 헤더를 꾸밀 수 없지만, TLS를 종료하는 프록시 뒤에서도 모든 요청이 https로 리다이렉트되어 바꿨습니다.
- **mkcert로 신뢰된 인증서 발급**: 경고가 없지만 검토자가 mkcert를 설치하고 시스템 신뢰 저장소에 CA를 넣어야 합니다. 신뢰된 인증서로 `localhost`를 열면 HSTS 문제도 커집니다.
- **Nginx가 직접 TLS 종료**: 운영 Nginx 설정과 달라지고, 인증서를 만들 방법이 따로 필요합니다.
- **로컬에서만 production 설정 완화(`CSRF_TRUSTED_ORIGINS` 등)**: 운영과 다른 설정으로 확인하게 되고, 그 값이 운영 설정에 섞일 수 있습니다.
- **Caddy용 포트를 따로 배정**: 개발 스택과 동시에 실행할 수 있지만, worktree 포트 배정과 `.env` 키가 늘어납니다.
- **sync worker 수만 늘리기**: 처리량은 늘지만 keep-alive를 지원하지 않아 임시 포트 고갈이 그대로 남습니다.
- **gevent**: 표준 라이브러리를 monkey patch해야 하고, psycopg, redis-py, OpenTelemetry가 그 위에서 동작하는지 따로 확인해야 합니다. 요청이 I/O를 거의 기다리지 않아 얻는 것도 적습니다.
- **ASGI(Uvicorn worker)**: 뷰와 DRF가 동기라 이득이 없고, 계측과 실행 방식을 함께 바꿔야 합니다.
- **CPU 수로 worker 수 계산(`2 × 코어 + 1`)**: Gunicorn 문서의 시작값이지만, 컨테이너 안의 `os.cpu_count()`는 CPU 제한이 아니라 호스트의 CPU 수를 반환해 worker가 너무 많이 실행될 수 있습니다.
- **`gunicorn.conf.py`**: 설정을 한곳에 모을 수 있지만, 바꿀 값은 worker 수 하나이고 `WEB_CONCURRENCY`로 충분합니다.
- **`Dockerfile`의 `ENV`에 worker 수 기본값**: compose가 값 없이 전달하는 변수는 셸과 `.env`에 값이 없으면 이미지의 값까지 비웁니다. 기본값을 두 곳에 두지 않으려고 compose에만 둡니다.
- **커널의 임시 포트 범위와 TIME_WAIT 재사용 조정**: 연결을 계속 새로 여는 비용은 남고, 호스트 sysctl은 환경마다 따로 정해야 합니다.
- **`--preload`**: worker끼리 메모리를 공유하고 시작이 빨라지지만, 앱과 계측이 fork 전에 초기화되어 자식 프로세스에서 계측이 동작하지 않습니다.

## 결과

- `docker compose up` 한 줄로 개발 스택이 실행되고, 같은 파일로 운영 형태도 확인할 수 있습니다.
- 검토자는 `docker compose -f compose.yml up` 뒤 `https://127.0.0.1:<HTTP_PORT>/`로 운영 형태를 씁니다. 메일 링크(`SITE_URL`)와 이미지 주소도 이 주소를 씁니다.
- 개발 스택으로 돌아가기 전에 `docker compose -f compose.yml down`으로 운영 형태를 중지해야 합니다. 개발 스택에서는 Caddy가 꺼진 서비스라 `make down`이 Caddy를 중지하지 않고, Caddy가 포트를 계속 차지합니다.
- Nginx는 클라이언트가 보낸 `X-Forwarded-Proto`를 믿습니다. 운영에서는 Nginx 앞에 TLS를 종료하는 프록시(ALB)를 반드시 둡니다.
- compose 밖에서 이미지를 실행하는 배포 설정은 `WEB_CONCURRENCY`를 직접 정해야 합니다. 정하지 않으면 worker 1개로 실행됩니다.
- web의 DB 연결은 최대 `WEB_CONCURRENCY × 4`개입니다. `CONN_MAX_AGE`가 60초라 스레드마다 연결을 유지합니다. `WEB_CONCURRENCY`를 올릴 때는 Celery worker의 연결과 합쳐 PostgreSQL의 `max_connections`(기본 100)를 넘지 않는지 확인합니다.
- worker마다 메트릭을 따로 내보내 Prometheus에서 `instance`가 다른 시리즈가 됩니다. 대시보드는 `sum`으로 합쳐 봅니다.
- `collectstatic`은 정적 파일 볼륨을 덮어쓰기만 하므로 지운 파일이 남을 수 있습니다. 문제가 되면 `--clear`를 검토합니다.
- 로컬 부하 테스트는 여러 컨테이너가 같은 Docker VM의 CPU를 나눠 쓰므로, 그 결과로 운영 worker 수를 정하지 않습니다.
