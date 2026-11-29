# 0009. 설정 분리와 비밀값 관리

- 상태: 승인
- 날짜: 2026-11-29

## 맥락

같은 코드가 로컬, 테스트, 운영에서 서로 다른 설정으로 돌아야 합니다. 비밀값(DB·Redis 비밀번호, `SECRET_KEY`)은 저장소와 compose 파일에 들어가면 안 됩니다.

## 결정

**settings**

- `src/config/settings/`를 `base.py`, `local.py`, `test.py`, `production.py`로 나누고 `DJANGO_SETTINGS_MODULE`로 고릅니다.
- 기본값은 `manage.py`가 `local`, `wsgi.py`·`asgi.py`와 Docker 이미지가 `production`, pytest와 mypy가 `test`입니다.
- 환경변수는 django-environ으로 읽습니다. 루트에 `.env`가 있으면 읽되, 이미 설정된 환경변수는 덮어쓰지 않습니다. 그래서 컨테이너에서는 compose가 넣은 값이 우선합니다.
- `production`은 HTTPS 리다이렉트, HSTS, 보안 쿠키를 켭니다. 로드밸런서 헬스체크가 HTTP로 들어오므로 `/healthz`는 HTTPS 리다이렉트에서 제외합니다.
- `make check`가 `check --deploy --fail-level WARNING`으로 운영 설정의 보안 경고를 막습니다.

**비밀값**

- compose에는 비밀값을 `${VAR:?}` 필수 참조로만 쓰고 기본값을 두지 않습니다. `.env`가 없거나 값이 비어 있으면 compose가 실행되지 않습니다.
- `.env`는 커밋하지 않습니다. `.env.example`에 키를 두고 비밀값은 비워 둡니다.
- 새 환경변수가 생기면 `.env.example`에 키를 추가합니다.
- CI는 실행할 때마다 무작위 비밀값을 만듭니다.

## 검토한 대안

- **settings 파일 하나 + 환경변수 분기**: 파일 하나에 조건문이 늘어나, 어떤 환경에서 무엇이 켜지는지 읽기 어렵습니다.
- **compose에 개발용 기본 비밀번호**: 편하지만 그 값이 그대로 운영에 쓰일 위험이 있습니다.

## 결과

- 처음 실행할 때 `.env.example`을 복사하고 비밀값을 직접 채워야 합니다.
- compose 환경변수는 `docker inspect`로 보입니다. 운영에서는 Secrets Manager로 옮깁니다(M7).
