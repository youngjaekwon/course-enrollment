# 0007. 설정과 비밀값

- 상태: 승인
- 날짜: 2026-12-02

## 맥락

- 같은 코드가 로컬, 테스트, 운영에서 서로 다른 설정으로 실행되어야 합니다.
- DB·Redis 비밀번호와 `SECRET_KEY` 같은 비밀값은 저장소와 compose 파일에 들어가면 안 됩니다.
- Google Sheets 내보내기와 Sentry는 선택 기능입니다. 개발 환경과 CI에는 Google 계정과 Sentry 프로젝트가 없습니다.

## 결정

### settings

- `src/config/settings/`를 `base`, `local`, `test`, `production`으로 나누고 `DJANGO_SETTINGS_MODULE`로 고릅니다. 환경별 차이는 해당 파일에만 둡니다.
- 기본값은 `manage.py`가 `local`, `wsgi.py`·`asgi.py`와 Docker 이미지가 `production`, pytest와 mypy가 `test`입니다.
- 환경변수는 django-environ으로 읽습니다. 루트의 `.env`가 있으면 읽지만, 이미 설정된 환경변수는 덮어쓰지 않습니다. 그래서 컨테이너에서는 compose가 넣은 값이 우선합니다.
- `production`은 HTTPS 리다이렉트, HSTS, 보안 쿠키를 켭니다. 로드밸런서 헬스체크는 HTTP로 들어오므로 `/healthz`는 HTTPS 리다이렉트에서 제외합니다.
- `make check`는 `check --deploy --fail-level WARNING`으로 운영 설정의 보안 경고를 막습니다.

### 비밀값

- compose에서 비밀값은 `${VAR:?}` 필수 참조로만 쓰고 기본값을 두지 않습니다. `.env`가 없거나 값이 비어 있으면 compose가 실행되지 않습니다.
- `.env`는 커밋하지 않습니다. `.env.example`에 키만 두고 비밀값은 비워 둡니다. 새 환경변수가 생기면 `.env.example`에 키를 추가합니다.
- `.env`는 `scripts/create-env.sh`로 만듭니다. 스크립트가 `.env.example`을 복사하고 비밀값을 무작위로 채웁니다.
- CI는 실행할 때마다 무작위 비밀값을 생성합니다.
- 운영(AWS)에서는 비밀값을 Secrets Manager에 두고 task 정의를 거쳐 환경변수로 넣습니다([AWS 배포 구조](0012-aws-deployment.md)). 앱은 똑같이 환경변수로 읽습니다.

### 선택 기능의 예외

- `GOOGLE_SERVICE_ACCOUNT_JSON`, `GOOGLE_SHEETS_SPREADSHEET_ID`, `SENTRY_DSN`은 `${VAR:-}`로 받습니다. 빈 값은 그 기능을 끈다는 뜻입니다.
- 이 값들은 비어 있어도 기본 비밀번호가 운영에 쓰이는 위험이 없습니다. 반대로 필수 값으로 두면 모든 개발자와 CI가 가짜 값을 넣어야 compose를 실행할 수 있습니다.

## 검토한 대안

- **settings 파일 하나와 환경변수 분기**: 파일 하나에 조건문이 늘어나, 어떤 환경에서 무엇이 켜지는지 읽기 어렵습니다.
- **compose에 개발용 기본 비밀번호**: 편하지만 그 값이 그대로 운영에 쓰일 위험이 있습니다.
- **선택 기능의 값도 필수(`${VAR:?}`)로 받기**: 규칙은 하나로 유지되지만, CI 워크플로에 가짜 값을 넣어야 하고 모든 개발자가 값을 넣어야 compose를 실행할 수 있습니다.

## 결과

- 처음 실행할 때 `scripts/create-env.sh`로 `.env`를 만들어야 합니다.
- compose 환경변수는 `docker inspect`로 보입니다. 로컬 전용이고, 운영은 Secrets Manager를 사용합니다.
