# course-enrollment

교육 서비스의 핵심 흐름인 "교육 소개 → 신청 접수 → 신청 관리"를 구현한 프로젝트입니다.

## 빠른 시작

필요한 도구: Python 3.14, [uv](https://docs.astral.sh/uv/), Docker

```bash
cp .env.example .env
make setup
make up
```

`.env`의 `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `REDIS_PASSWORD`, `S3_SECRET_ACCESS_KEY`는 비어 있으므로 직접 채워야 합니다. 예를 들어 `openssl rand -hex 32`로 만든 값을 넣습니다. `.env`가 없거나 값이 비어 있으면 compose가 실행되지 않습니다.

처음 실행했다면 더미 교육과 신청을 넣고 관리자 계정을 만듭니다.

```bash
docker compose exec web python manage.py create_dummy_data
docker compose exec web python manage.py createsuperuser
```

`create_dummy_data`는 교육이 하나도 없을 때만 실행한 날을 기준으로 교육 약 160개와 신청 약 5,000건을 넣습니다. 개수는 `--courses`, `--applications`로 바꾸고 그 값의 ±10% 안에서 정해집니다. 같은 `--seed`로 실행하면 같은 데이터가 나옵니다. 더미 신청에는 확인 메일과 연락일 안내 메일이 나가지 않습니다.

실행 후 확인할 주소:

- 헬스체크: http://localhost:8000/healthz
- Django admin: http://localhost:8000/admin/
- API 문서(Swagger UI): http://localhost:8000/api/docs/
- 보낸 메일(Mailpit): http://localhost:8025/
- 메트릭·트레이스·로그(Grafana): http://localhost:3000/ (대시보드 `course-enrollment`)

## Google Sheets 내보내기 (선택)

관리자는 `POST /api/admin/applications/export/`로 현재 필터 조건의 신청 목록을 스프레드시트의 새 탭에 내보냅니다. 접수일이나 연락 가능 날짜 중 한 기간을 꼭 정해야 합니다. 시트에는 worker가 쓰고, 결과(시트 링크나 실패 이유)는 응답의 `Location` 주소나 Django admin의 내보내기 기록에서 봅니다. 설정하지 않으면 이 기능만 꺼진 채로 실행되고, 내보내기 요청은 404를 받습니다. 켜는 방법은 다음과 같습니다.

1. [Google Cloud 콘솔](https://console.cloud.google.com/)에서 프로젝트를 고르고 **Google Sheets API**를 사용 설정합니다.
2. **IAM 및 관리자 → 서비스 계정**에서 서비스 계정을 만듭니다. 역할은 주지 않아도 됩니다.
3. 서비스 계정의 **키** 탭에서 JSON 키를 만들어 내려받습니다.
4. 내보낼 스프레드시트를 만들고, 서비스 계정 이메일(`...@<프로젝트>.iam.gserviceaccount.com`)에 **편집자**로 공유합니다.
5. `.env`에 두 값을 넣고 `make up`으로 다시 실행합니다.

```bash
GOOGLE_SERVICE_ACCOUNT_JSON='<키 파일 내용을 한 줄로>'
GOOGLE_SHEETS_SPREADSHEET_ID=<스프레드시트 주소 /d/와 /edit 사이의 값>
```

키 파일 내용은 `python3 -c "import json,sys; print(json.dumps(json.load(sys.stdin), separators=(',', ':')))" < key.json`으로 한 줄로 만듭니다. 작은따옴표로 감싸야 `\n`이 그대로 전달됩니다. 키 파일과 `.env`는 커밋하지 않습니다.

연동이 없어도 `GET /api/admin/applications/export.csv`로 같은 조건의 신청 목록을 CSV 파일로 받을 수 있습니다.

## Sentry 연동 (선택)

`SENTRY_DSN`을 넣으면 web, worker, beat의 오류를 [sentry.io](https://sentry.io/)로 보냅니다. 비워 두면 Sentry는 켜지지 않습니다. 신청자의 개인정보는 요청 본문, 오류 지점의 변수, SQL 값, 예외 메시지, 검색어, 클라이언트 IP 어디에도 실어 보내지 않습니다([ADR 0055](docs/adr/0055-sentry-error-reporting.md)).

1. sentry.io에서 Django 프로젝트를 만듭니다.
2. **Settings → Projects → (프로젝트) → Client Keys (DSN)**의 DSN을 `.env`에 넣고 `make up`으로 다시 실행합니다.

```bash
SENTRY_DSN=https://<key>@o<orgId>.ingest.<지역>.sentry.io/<projectId>
```

## 명령

| 명령 | 용도 |
|---|---|
| `make check` | 린트, 타입, 의존 방향, 테스트, Django 검사 |
| `make up` / `make down` | 개발 스택 실행·중지 |
| `docker compose -f compose.yml up` | 운영 형태로 실행 (Caddy → Nginx → Gunicorn, production 설정) |
| `docker compose -f compose.yml run --rm k6 run <스크립트>` | 부하 테스트 ([docs/load-testing.md](docs/load-testing.md)) |

운영 형태는 `https://127.0.0.1:8000/`처럼 `127.0.0.1`과 `HTTP_PORT`로 엽니다. 인증서는 Caddy가 로컬에서 발급하므로 처음 열 때 브라우저 경고를 넘깁니다. 개발 스택으로 돌아가기 전에 `docker compose -f compose.yml down`으로 운영 형태를 내립니다.

## 사용 기술

| 계층 | 기술 |
|---|---|
| 백엔드 | Python 3.14, Django 5.2 LTS, Django REST Framework |
| DB / 캐시 | PostgreSQL 18, Redis 8 |
| 작업 큐 / 스케줄 | Celery(브로커 Redis), django-celery-beat |
| 메일 | SMTP, Mailpit(로컬에서 메일 서버 대신) |
| 파일 저장소 | 로컬 디스크(개발), Amazon S3(운영), SeaweedFS(로컬에서 S3 대신) |
| 서버 | Nginx, Gunicorn |
| 관측성 | django-structlog(JSON 로그), OpenTelemetry, Grafana, Prometheus, Tempo, Loki, Alloy, Sentry(선택) |
| 실행 환경 | Docker Compose, uv |
| 품질 | ruff, mypy (django-stubs), import-linter, pytest, pre-commit, GitHub Actions |

## 설계 의도

결정과 그 이유는 [docs/adr](docs/adr/README.md)에 기록했습니다. 테스트 작성 규칙은 [docs/testing.md](docs/testing.md)에 있습니다.

## 배포 계획

AWS 서울 리전에서 ECS Fargate(Nginx + Gunicorn, Celery worker, beat), RDS PostgreSQL, ElastiCache, S3, SES, ALB를 씁니다. 예상 트래픽(교육 20개 × 신청자 100명)과 부하 테스트 측정값으로 정한 크기, 구성도, 실제로 배포할 때 바꿀 것은 [ADR 0056](docs/adr/0056-aws-deployment-architecture.md)에 있습니다.

## 진행 상황

작업은 GitHub 이슈와 마일스톤으로 관리합니다. 마일스톤 구성은 [ADR 0008](docs/adr/0008-api-first-development-order.md)을 참고하세요.
