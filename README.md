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

처음 실행했다면 샘플 교육을 불러오고 관리자 계정을 만듭니다.

```bash
docker compose exec web python manage.py loaddata sample_courses
docker compose exec web python manage.py createsuperuser
```

실행 후 확인할 주소:

- 헬스체크: http://localhost:8000/healthz
- Django admin: http://localhost:8000/admin/
- API 문서(Swagger UI): http://localhost:8000/api/docs/

## 명령

| 명령 | 용도 |
|---|---|
| `make check` | 린트, 타입, 의존 방향, 테스트, Django 검사 |
| `make up` / `make down` | 개발 스택 실행·중지 |
| `docker compose -f compose.yml up` | 운영 형태로 실행 (Nginx → Gunicorn, production 설정) |

## 사용 기술

| 계층 | 기술 |
|---|---|
| 백엔드 | Python 3.14, Django 5.2 LTS, Django REST Framework |
| DB / 캐시 | PostgreSQL 18, Redis 8 |
| 파일 저장소 | 로컬 디스크(개발), Amazon S3(운영), SeaweedFS(로컬에서 S3 대신) |
| 서버 | Nginx, Gunicorn |
| 실행 환경 | Docker Compose, uv |
| 품질 | ruff, mypy (django-stubs), import-linter, pytest, pre-commit, GitHub Actions |

## 설계 의도

결정과 그 이유는 [docs/adr](docs/adr/README.md)에 기록했습니다. 테스트 작성 규칙은 [docs/testing.md](docs/testing.md)에 있습니다.

## 진행 상황

작업은 GitHub 이슈와 마일스톤으로 관리합니다. 마일스톤 구성은 [ADR 0008](docs/adr/0008-api-first-development-order.md)을 참고하세요.
