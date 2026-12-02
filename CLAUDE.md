# course-enrollment

교육 소개 → 신청 접수 → 신청 관리 서비스. Django 5.2 + DRF + PostgreSQL, 화면은 Django 템플릿 + Vanilla JS.

## 명령

| 명령 | 용도 |
|---|---|
| `make setup` | 의존성 설치, git 훅 설치 |
| `make check` | 린트, 타입, 의존 방향, 테스트, Django 검사 전부. 작업을 끝내기 전에 반드시 통과 |
| `make up` / `make down` | 개발 스택(compose + override) 실행·중지 |
| `uv run python src/manage.py <cmd>` | Django 관리 명령 |
| `docker compose -f compose.yml up` | 운영 형태(Caddy → Nginx → Gunicorn, production 설정)로 실행. 주소는 `https://127.0.0.1:<HTTP_PORT>/`, 개발 스택으로 돌아가기 전에 `docker compose -f compose.yml down` |

- `.env`는 사용자가 `scripts/create-env.sh`로 만든다. 없으면 compose가 실행되지 않는다.
- 의존성은 `uv add <pkg>` / `uv add --dev <pkg>`로 추가한다. `pyproject.toml`을 직접 고치지 않는다.

## 구조

- `src/`: Django 코드. `config/`, 앱들, 앱이 함께 쓰는 `common/`, 공용 `templates/`·`static/`
- 화면(템플릿, CSS, JS)은 [docs/frontend.md](docs/frontend.md)와 DEBUG에서 열리는 컴포넌트 목록 페이지(`/_components/`)를 따른다
- `tests/`: pytest
- `nginx/`, `caddy/`, `observability/`, compose 파일, `Dockerfile`: 실행 환경
- `loadtest/`: k6 부하 테스트
- `docs/adr/`: 결정 기록

의존 방향과 앱 내부 레이어는 [ADR 0003](docs/adr/0003-app-structure-and-data-model.md), [ADR 0013](docs/adr/0013-model-queries-and-serializers.md), [ADR 0027](docs/adr/0027-shared-common-package.md)을 따르고 import-linter가 강제한다.

- 앱 사이: `config` → `notifications`, `exports` → `applications` → `courses` → `common`. `common`에는 두 앱 이상이 쓰고 특정 도메인에 속하지 않는 코드만 둔다
- 앱 안: `api` · `admin` · `tasks` · `receivers` · `views` · `urls` → `schemas` → `serializers` → `services` → `models`
- API 문서 데코레이터(`@extend_schema`)는 `schemas.py`에 두고 `api.py`에서 import해 붙인다
- 조회 조건(공개 여부, 함께 가져올 관계, 정렬)은 모델의 QuerySet과 `Meta`에 두고, 템플릿 뷰와 API가 같이 쓴다
- `services`는 여러 모델, 트랜잭션, 캐시, 외부 효과가 얽힌 로직에만 만든다. 쿼리 하나를 감싸는 함수는 만들지 않는다

## 코드 규칙

- **주석과 docstring을 달지 않는다.** 코드는 이름만으로 설명되어야 한다. 의도가 안 보이면 변수나 함수로 추출해 이름을 붙인다.
  - 라이브러리가 자동 생성한 주석(마이그레이션 헤더 등)은 그대로 둔다.
  - 결정의 배경은 ADR, 알려진 한계나 임시 처리는 GitHub 이슈로 남긴다.
  - YAML, Dockerfile, nginx 설정, Makefile 같은 설정 파일도 같다.
- **인라인 `# noqa`, `# type: ignore`를 쓰지 않는다.** 예외가 꼭 필요하면 이유를 PR에 적고 `pyproject.toml`이나 `biome.json`에 추가한다(사용자 승인 필요).
- **compose의 비밀값은 `${VAR:?}`로만 쓴다.** 기본값(`${VAR:-...}`)을 두지 않는다. 새 환경변수는 `.env.example`에 키를 추가한다.
- settings는 `base` / `local` / `test` / `production`으로 나뉜다. 환경별 차이는 해당 파일에만 둔다.
- 외부 입력은 경계(serializer, form)에서 검증하고, 안쪽 코드는 검증된 값을 믿는다.
- 시간은 `Asia/Seoul`, `USE_TZ=True`. 날짜 비교는 `timezone.localdate()`를 쓴다.

## 테스트

- 사용자가 관찰할 수 있는 동작을 검증한다. 내부 구현을 테스트하지 않는다.
- 파일 위치, 파일 안 순서, 공통 fixture(`conftest.py`), 테스트 환경(DB, 캐시, Celery)은 [docs/testing.md](docs/testing.md)를 따른다.

## 작업 흐름

1. GitHub 이슈 하나(이어진 이슈 묶음이면 묶음 전체)를 맡는다. 이슈에 없는 기능은 만들지 않는다.
2. 브랜치: `<type>/<이슈번호>-<짧은-설명>` (예: `feat/12-course-api`)
3. 커밋: Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`, `test:`, `refactor:`)
4. PR 본문에 `Closes #N`(묶음이면 모두), 실제로 동작을 확인한 증거를 남긴다.
5. CI가 통과하면 squash merge한다.

- git 훅을 우회하지 않는다(`--no-verify`, `-n`, `SKIP=`). 훅으로 막혀 있다.
- 다른 이슈를 동시에 작업할 때는 사용자가 `/worktree <이슈번호>`로 worktree를 만든다. worktree마다 개발 스택, 포트, DB가 따로다([ADR 0017](docs/adr/0017-parallel-worktrees.md)).
- 병렬 작업 중 ADR 번호는 PR을 만들기 직전에 main 기준으로 정한다. `uv.lock` 충돌은 rebase한 뒤 `uv lock`으로 다시 만든다.
- 되돌리기 어렵거나 대안이 있었던 결정은 같은 PR에 ADR을 추가한다. 형식은 [docs/adr/README.md](docs/adr/README.md).
- 사람이 읽는 문서(README, DESIGN.md, `docs/`)와 이슈·PR 본문은 존댓말(합니다체)로 쓴다.

## 교정이 반복될 때

같은 지적이 두 번 나오면 문서에 한 줄 더 쓰기 전에, 위에서부터 가능한 곳으로 옮긴다.

1. 구조(타입, 경계, API 설계)
2. 정적 검사(린트 규칙, 테스트)
3. 이 문서

## 승인이 필요한 파일

검사 기준을 담은 파일은 편집할 때 사용자 승인을 받는다: `pyproject.toml`, `biome.json`, `.pre-commit-config.yaml`, `Makefile`, `.github/workflows/`, `.claude/`. 검사를 통과시키려고 규칙을 끄거나 기준을 낮추지 않는다.
