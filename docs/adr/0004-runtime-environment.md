# 0004. 실행 환경: uv, Docker Compose, Nginx, Gunicorn

- 상태: 승인, Nginx의 `X-Forwarded-Proto` 전달 시점은 대체됨 ([0026](0026-load-testing.md))
- 날짜: 2026-11-29

## 맥락

로컬, CI, 운영이 같은 버전과 같은 구성으로 돌아야 합니다. 프록시 헤더, HTTPS 리다이렉트, 정적 파일 서빙은 runserver로 확인할 수 없으므로, 운영과 같은 형태(리버스 프록시 → WSGI 서버)를 로컬에서도 띄울 수 있어야 합니다.

## 결정

**도구 버전**

- Python 버전은 `.python-version`(3.14)과 `pyproject.toml`의 `requires-python`에 둡니다.
- 의존성은 uv로 관리하고 `uv.lock`을 커밋합니다.
- gitleaks pre-commit 훅은 Go로 빌드됩니다. Go가 없으면 pre-commit이 직접 내려받으므로 따로 설치하지 않아도 됩니다.

**컨테이너 구성**

| 서비스 | 역할 |
|---|---|
| nginx | 리버스 프록시, `/static/` 서빙 |
| web | Gunicorn + Django (production 설정) |
| release | 배포 전 1회 실행: `migrate`, `collectstatic` |
| db | PostgreSQL 18 |
| redis | 캐시, 이후 Celery 브로커 |

- `compose.yml`은 운영 형태입니다. `compose.override.yml`은 `docker compose up`을 실행할 때 자동으로 합쳐져 개발 형태(local 설정, runserver, `src/` 마운트, DB·Redis 포트 노출)가 됩니다.
- 운영 형태만 띄울 때는 `docker compose -f compose.yml up`을 씁니다.
- `release`가 끝나야 `web`이 뜨고, `web` healthcheck(`/healthz`)가 통과해야 `nginx`가 뜹니다.
- 정적 파일은 `release`가 `static` 볼륨에 모으고, Nginx가 읽기 전용으로 마운트합니다.
- 이미지는 `python:3.14-slim` 위에 uv로 의존성만 설치하고, 홈 디렉터리(`/home/app`)가 있는 비루트 사용자로 실행합니다. Gunicorn은 control socket을 홈 아래에 만듭니다.

## 검토한 대안

- **WhiteNoise로 정적 파일 서빙**: Nginx가 이미 앞단에 있으므로 정적 파일도 Nginx가 맡습니다.
- **web 시작 시 migrate 실행**: web을 여러 개 띄우면 마이그레이션이 동시에 돌 수 있습니다. 별도 `release` 단계가 운영 배포 흐름과 맞습니다.
- **이미지 빌드 시 collectstatic**: settings를 불러오려면 빌드 시점에 비밀값이 필요합니다.

## 결과

- `docker compose up` 한 줄로 개발 스택이 뜨고, 같은 파일로 운영 형태도 확인할 수 있습니다.
- `collectstatic`은 정적 파일 볼륨을 덮어쓰기만 하므로, 지운 파일이 남을 수 있습니다. 문제가 되면 `--clear`를 검토합니다.
- AWS에 배포할 때 ALB가 TLS를 종료하면, Nginx가 `X-Forwarded-Proto`를 그대로 넘기도록 바꿔야 합니다(M7).
