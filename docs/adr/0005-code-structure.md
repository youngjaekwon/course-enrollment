# 0005. 코드 구조

- 상태: 승인
- 날짜: 2026-12-02

## 맥락

- 교육, 신청, 메일, 내보내기는 바뀌는 이유가 서로 다릅니다. 경계를 처음부터 정하지 않으면 앱끼리 서로 import하는 구조가 퍼집니다.
- 템플릿 뷰와 API가 같은 조회 조건을 씁니다. 이 조건은 대부분 "공개된 교육만", "커리큘럼을 함께 가져옴"처럼 모델에 대한 조건입니다.
- 관리자 API 기반 클래스, 응답 문서, `public_id` 추상 모델처럼 특정 도메인에 속하지 않는 코드를 여러 앱이 함께 씁니다. 앱마다 따로 두면 한쪽만 바뀌어도 알 수 없습니다.

## 결정

### 디렉터리

- Django 코드는 `src/`에 둡니다(`manage.py`, `config/`, 앱, `common/`, 공용 `templates/`와 `static/`).
- 루트에는 실행 환경 파일(`nginx/`, `caddy/`, `observability/`, compose 파일, `Dockerfile`)과 `tests/`, `docs/`를 둡니다.

### 앱과 의존 방향

| 앱 | 역할 |
|---|---|
| `courses` | 교육, 커리큘럼, 분야 |
| `applications` | 신청과 신청 관리 |
| `notifications` | 메일 작업과 발송 기록 |
| `exports` | Google Sheets·CSV 내보내기 |
| `common` | 두 앱 이상이 쓰고 특정 도메인에 속하지 않는 코드 |

- 의존 방향은 `config` → `notifications`, `exports` → `applications` → `courses` → `common`입니다. `notifications`와 `exports`는 서로 import하지 않습니다.
- 신청이 접수되면 메일을 보내야 하지만 `applications`는 `notifications`를 import할 수 없습니다. 그래서 `notifications`가 신청 저장 시그널을 구독하고, 커밋된 뒤 메일 작업을 큐에 넣습니다.
- `common`은 의존 방향의 맨 아래에 두고 어떤 앱도 import하지 않습니다. 테이블과 admin이 없으므로 Django 앱으로 등록하지 않습니다.
- 한 앱만 쓰는 코드는 일반적인 코드여도 `common`에 미리 옮기지 않습니다. 두 앱 이상이 쓰게 될 때 옮깁니다. 도메인 규칙은 `common`에 두지 않습니다.

### 앱 안의 레이어

- 위에서 아래로만 import합니다: `api` · `admin` · `tasks` · `receivers` · `views` · `urls` → `schemas` → `serializers` → `services` → `models`. `common`도 같은 레이어를 따릅니다.
- 공개 여부, 함께 가져올 관계, 기본 정렬 같은 조회 조건은 모델의 QuerySet 메서드와 `Meta`에 둡니다. 템플릿 뷰와 API가 이 QuerySet을 함께 사용합니다.
- `services`는 여러 모델, 트랜잭션, 캐시, 외부 효과(메일 작업 등)가 얽힌 로직에만 만듭니다. 쿼리 하나를 감싸는 함수는 만들지 않습니다. 애매하면 모델에 먼저 두고, 위 조건이 생기면 `services`로 옮깁니다.
- serializer는 `serializers.py`에, API 뷰는 `api.py`에, API 문서 데코레이터는 `schemas.py`에 둡니다.

### 화면 사이의 링크

- 템플릿의 `{% url %}`과 JS의 주소 문자열이 다른 앱의 화면이나 API를 가리키는 것은 의존 방향과 상관없이 허용합니다. 의존 방향은 Python import에만 적용합니다.
- 다른 앱의 주소는 이름이 있는 URL(`{% url 'app:name' %}`)로 씁니다. 템플릿이 그린 링크가 있으면 JS는 그 `href`를 읽어 사용합니다.

앱 사이 의존 방향과 앱 안의 레이어는 import-linter가 `make check`에서 검사합니다.

## 검토한 대안

- **앱 하나(`core`)에 모두 두기**: 처음에는 빠르지만 경계가 없어 아무 데서나 import할 수 있습니다.
- **`applications`가 `notifications`를 직접 호출**: 흐름이 잘 보이지만 순환 의존이 생기기 쉽습니다. 시그널은 흐름이 덜 보이는 대신 의존 방향을 한쪽으로 고정합니다.
- **루트에 앱을 두는 평면 구조**: `nginx/` 같은 실행 환경 디렉터리와 Django 앱이 같은 높이에 섞입니다.
- **공유 로직을 모두 `services`에 두기**: 처음에는 이 규칙이었습니다. 규칙은 단순하지만, 쿼리 하나를 감싸는 함수와 DRF generic view가 이미 하는 조회·404 처리를 다시 구현하는 코드만 늘어나서 바꿨습니다.
- **serializer를 `api.py`에 함께 두기**: 파일은 적지만, 입력 검증이 커지면 검증 규칙과 요청 처리가 한 파일에 섞입니다.
- **공통 코드를 쓰는 앱 중 하나나 `config`에 두기**: 다른 앱이 도메인과 상관없는 코드 때문에 그 앱에 의존합니다. `config`는 의존 방향의 맨 위라서 앱이 import할 수 없습니다.
- **앱마다 같은 정의를 따로 두기**: 앱 사이 의존은 없지만, 한쪽만 바뀌어도 검사에서 잡히지 않습니다.
- **화면 링크 주소를 뷰가 context로 넘기기**: 템플릿이 다른 앱 이름을 모르게 되지만, 뷰가 `reverse()`를 호출하므로 의존은 그대로이고 화면마다 context만 늘어납니다.
- **신청 화면을 `courses`로, CSV 다운로드를 `applications`로 옮기기**: 방향은 맞지만, 앱이 맡은 도메인과 모델이 섞입니다.

## 결과

- 메일을 시그널로 보내므로, 메일이 실제로 나가는지는 테스트로 확인합니다.
- pytest `pythonpath`, mypy `mypy_path`, `lint-imports`에 `src/`를 경로로 넣어야 합니다.
- `common`은 어디서나 import할 수 있어 무엇이든 모이기 쉽습니다. 두 앱 이상이 쓰는지, 도메인 규칙이 아닌지를 옮길 때마다 확인합니다.
- 다른 앱의 URL 이름을 바꾸면 그 이름을 쓰는 템플릿이 렌더링할 때 `NoReverseMatch`로 실패하고, 화면 테스트가 이를 잡습니다. JS에 적은 주소 문자열은 검사로 잡히지 않으므로, 주소를 바꿀 때는 `src/*/static`에서 그 주소를 찾아 함께 고칩니다.
