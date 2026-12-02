# 테스트 작성 규칙

`tests/`의 테스트를 어디에 어떤 형식으로 작성하는지 정합니다. 테스트는 `make check`에서 실행되고, 커버리지가 90%보다 낮으면 실패합니다.

## 검증 대상

- 사용자가 관찰할 수 있는 동작을 검증합니다. API 응답, 화면, DB 상태, 발송한 메일이 해당합니다. 내부 함수 호출 여부나 구현 방식은 검증하지 않습니다.
- 데이터가 늘어도 쿼리 수가 같아야 하는 조회는 `django_assert_num_queries`로 쿼리 수를 고정합니다.
- 렌더링된 HTML은 `assertInHTML`로 비교합니다. 속성 몇 개만 확인할 때는 속성 사이 공백을 `\s+`로 허용하는 정규식을 사용합니다. 템플릿 포맷터가 바꾸는 줄바꿈과 들여쓰기에 테스트가 영향을 받지 않게 하기 위해서입니다.
- 문제를 막으려고 추가한 검사(캐시 무효화, 스키마 경고 검사 등)는 막으려는 코드를 잠시 빼면 테스트가 실패하는지 확인하고, 그 결과를 PR에 적습니다.
- pytest로 확인할 수 없는 운영 전용 동작(예: production settings에서만 바뀌는 권한)은 직접 확인한 결과를 PR에 남깁니다.

## 파일 위치

테스트 대상과 같은 경로에 `test_<파일 이름>.py`로 둡니다.

| 대상 | 테스트 |
|---|---|
| `src/courses/api.py` | `tests/courses/test_api.py` |
| `src/config/health.py` | `tests/config/test_health.py` |
| `src/applications/management/commands/create_dummy_data.py` | `tests/applications/management/commands/test_create_dummy_data.py` |

여러 파일이 함께 만드는 동작은 핵심 로직이 있는 파일을 기준으로 둡니다. 예를 들어 캐시 무효화는 `receivers.py`에 있으므로 `test_receivers.py`에 둡니다. admin에서 저장했을 때 캐시가 갱신되는지는 admin 동작이므로 `test_admin.py`에 둡니다.

## 파일 안 순서

1. import
2. 상수(URL, 페이지 크기 등)
3. 이 파일에서만 쓰는 보조 함수
4. 이 파일에서만 쓰는 fixture
5. 테스트. 같은 주제끼리 모읍니다.

- 테스트 이름은 확인하는 동작을 문장으로 씁니다. 예: `test_deactivated_course_disappears`
- 테스트 본문은 준비, 실행, 확인을 빈 줄로 나눕니다.

## 공통 fixture

- 두 개 이상의 테스트 파일이 쓰는 fixture는 가장 가까운 `conftest.py`에 둡니다. 한 파일에서만 쓰면 그 파일에 둡니다.
- `conftest.py`는 import하지 않고, 필요한 것은 fixture 인자로 받습니다. 객체를 만들거나 값을 계산하는 보조 함수는 함수를 반환하는 fixture로 둡니다(예: `make_course`).
- fixture 인자에도 타입을 적습니다. 함수를 반환하는 fixture는 `Callable`로 적습니다(예: `make_course: Callable[..., Course]`).

## 테스트 환경

- **DB**: compose의 PostgreSQL을 사용합니다. `make test`가 db 컨테이너를 실행합니다. `--reuse-db`로 테스트 DB를 재사용하므로, 기존 마이그레이션을 고치거나 지웠다면 `uv run pytest --create-db`로 테스트 DB를 다시 만듭니다.
- **캐시**: test settings는 `LocMemCache`를 사용하고, 테스트마다 캐시를 비웁니다.
- **`transaction.on_commit`**: 테스트는 트랜잭션 안에서 실행되고 커밋되지 않습니다. 커밋 뒤 동작은 `django_capture_on_commit_callbacks(execute=True)`로 콜백을 실행해 확인합니다.
- **파일 업로드**: `settings.MEDIA_ROOT = tmp_path`로 바꿔 임시 디렉터리에 저장합니다.
- **Celery 작업**: test settings는 `CELERY_TASK_ALWAYS_EAGER`라서 `.delay()`가 그 자리에서 실행됩니다. 재시도도 기다리지 않고 바로 실행됩니다.
- **Google Sheets**: 테스트는 Google API를 호출하지 않습니다. `google_sheet` fixture로 가짜 스프레드시트를 받아, 기록된 탭과 값을 확인합니다. 테스트 파일은 타입을 적을 때만 `tests/exports/fakes.py`를 import합니다.

## 실행 방법

| 범위 | 명령 |
|---|---|
| 전체 검사 | `make check` |
| 테스트만 | `make test` |
| 파일 하나 | `uv run pytest tests/courses/test_api.py`. compose의 db가 실행 중이어야 합니다 |

테스트 코드도 ruff와 mypy strict를 통과해야 합니다.
