# 0003. 앱 구성, 의존 방향, 데이터 모델

- 상태: 승인, 앱 내부 레이어는 대체됨 ([0013](0013-model-queries-and-serializers.md)), 의존 방향에 `common`을 더함 ([0027](0027-shared-common-package.md)), 교육 분류와 일정을 더함 ([0031](0031-course-classification-and-schedule.md))
- 날짜: 2026-11-29

## 맥락

교육, 신청, 메일, 내보내기는 바뀌는 이유가 서로 다릅니다. 경계를 처음부터 정해 두지 않으면 앱끼리 서로 import하는 구조가 퍼집니다.

## 결정

**디렉터리**

- Django 코드는 `src/`에 둡니다(`src/manage.py`, `src/config/`, 앱 4개). 루트에는 인프라 파일(`nginx/`, compose, Dockerfile)과 `tests/`, `docs/`를 둡니다.

**앱과 의존 방향** (import-linter로 강제)

| 앱 | 역할 |
|---|---|
| `courses` | 교육, 커리큘럼 |
| `applications` | 신청, 상태 |
| `notifications` | 메일 작업, 발송 이력 |
| `exports` | Google Sheets 내보내기 |

- 의존 방향은 `config` → `notifications`, `exports` → `applications` → `courses`입니다.
- `notifications`와 `exports`는 서로 import하지 않습니다.
- 신청이 접수되면 메일을 보내야 하지만 `applications`는 `notifications`를 import할 수 없습니다. 그래서 `notifications`가 신청 생성 시그널을 구독하고, `transaction.on_commit`으로 작업을 큐에 넣습니다.

**앱 내부 레이어** (import-linter로 강제, 해당 모듈이 생길 때부터 적용)

- 위에서 아래로만 import합니다: `api` · `admin` · `tasks` · `receivers` · `views` · `urls` → `services` → `models`.
- 템플릿 뷰와 API가 같은 조회·변경 로직을 쓰므로, 그 로직은 `services`에 둡니다.

**데이터 모델**

| 모델 | 주요 필드 |
|---|---|
| Course | title, slug, summary, description, image, is_active |
| CurriculumItem | course(FK), order, title, description |
| Application | course(FK), name, email, postal_code, address, address_detail, contact_date, status, admin_memo, agreed_at, confirmation_sent_at, reminder_sent_at, created_at, updated_at |

- `Application`에 `UniqueConstraint(course, email)`을 걸어 중복 신청을 DB에서 막습니다.
- `status`는 `TextChoices`로, RECEIVED / REVIEWING / COMPLETED / CANCELED 중 하나입니다.
- `status`와 `contact_date`에 인덱스를 둡니다. 둘 다 관리자 필터와 안내 메일 스캔에 쓰입니다.

## 검토한 대안

- **앱 하나(`core`)에 모두 두기**: 처음에는 빠르지만, 경계가 없어 아무 데서나 import하게 됩니다.
- **`applications`가 `notifications`를 직접 호출**: 흐름은 명확하지만 순환 의존이 생기기 쉽습니다. 시그널은 흐름이 덜 보이는 대신 의존 방향이 한쪽으로 고정됩니다.
- **루트에 앱을 두는 평면 구조**: `nginx/` 같은 인프라 디렉터리와 Django 앱이 같은 높이에 섞여 구분하기 어렵습니다.

## 결과

- import-linter가 `make check`에서 경계 위반을 막습니다.
- 도구 설정에 `src/`를 경로로 넣어야 합니다: pytest `pythonpath`, mypy `mypy_path`, `PYTHONPATH=src lint-imports`.
- 메일을 시그널로 보내므로, 메일이 실제로 나가는지는 테스트로 확인합니다.
