# 0011. 외부 식별자: 내부 pk는 순차 정수, 교육은 한글 slug

- 상태: 승인, 교육 slug를 제목으로만 만드는 방식은 대체됨 ([0051](0051-course-slug-entered-by-operator.md)), fixture에 slug를 직접 적는 방식은 대체됨 ([0052](0052-dummy-data-command.md))
- 날짜: 2026-11-30

## 맥락

- 순차 pk를 URL이나 API에 노출하면 전체 건수와 생성 순서가 드러납니다. 번호를 바꿔 가며 다른 데이터를 조회해 볼 수도 있습니다.
- 내부 조인과 FK에는 작고 순서대로 쌓이는 정수 pk가 유리합니다.
- 교육 제목은 한글입니다. Django의 `slugify`와 admin 자동 채움은 기본 설정에서 한글을 지우므로 빈 slug가 됩니다.
- 운영자가 slug를 직접 정하는 방식은 쓰지 않기로 했습니다.

## 결정

**pk**

- 모든 모델의 pk는 `BigAutoField`(`DEFAULT_AUTO_FIELD`)로 두고 내부 조인과 FK에만 씁니다.
- API 응답, URL, 요청 본문에 pk를 넣지 않습니다.

**교육(`Course`)은 slug**

- `SlugField(allow_unicode=True, unique=True, editable=False)`로 한글을 허용합니다.
- 처음 저장할 때 서버가 `slugify(title, allow_unicode=True)`로 만듭니다. 같은 slug가 있으면 `-2`, `-3`을 붙입니다. 최대 100자이고, 넘치면 자릅니다.
- 제목을 바꿔도 slug는 바꾸지 않습니다. 이미 공유된 링크를 지키기 위해서입니다.
- slug로 만들 글자가 없는 제목(기호만 있는 제목)은 admin에서 거부합니다.
- `CurriculumItem`은 교육 상세 안에서만 보여 주므로 외부 식별자를 두지 않습니다.

**자연 키가 없는 모델은 UUID**

- 신청(`Application`, #5)처럼 slug로 쓸 값이 없는 모델은 `public_id = UUIDField(default=uuid.uuid7, unique=True, editable=False)`를 외부 식별자로 둡니다.
- uuid7은 Python 3.14 표준 라이브러리에 있습니다. 시간 순서로 만들어지므로 인덱스에 순서대로 쌓입니다.

**URL**

- `<slug:...>` 변환기는 ASCII만 받으므로 쓰지 않습니다. 템플릿 뷰는 `<str:slug>`를 씁니다.
- DRF 라우터의 기본 lookup 정규식(`[^/.]+`)은 한글을 받으므로 그대로 씁니다.

## 검토한 대안

- **운영자가 영문 slug를 직접 입력**: URL이 짧고 인코딩되지 않습니다. 하지만 교육을 만들 때마다 운영자가 slug를 정해야 합니다.
- **admin `prepopulated_fields`로 한글 slug 자동 채움**: 한 줄이면 되지만 admin 화면에서만 동작합니다. 같은 제목이 있으면 운영자가 직접 고쳐야 합니다.
- **pk를 URL에 그대로 노출**: 가장 단순하지만 건수와 순서가 드러납니다.
- **pk와 장식용 slug를 함께 쓰는 URL(`/courses/12/제목`)**: 읽기 좋지만 pk가 그대로 노출됩니다.
- **UUID를 pk로 사용**: 노출 문제는 없지만 FK와 인덱스가 16바이트가 되고, 사람이 읽을 수 있는 URL이 아닙니다.
- **Course에도 `public_id` 추가**: slug가 이미 외부 식별자 역할을 하므로 쓰는 곳이 없습니다.

## 결과

- 성능은 pk 조회와 거의 같습니다. slug의 고유 인덱스를 한 번 조회해 교육을 찾고, 그 뒤 조인은 정수 pk로 합니다.
- `reverse()`가 한글 slug를 UTF-8 퍼센트 인코딩합니다. 주소창에는 한글로 보이지만, 복사해서 붙이면 `%ED%8C%8C...` 형태로 보일 수 있습니다.
- `slugify`가 NFKC 정규화를 하므로 저장된 slug는 브라우저가 보내는 NFC 한글과 일치합니다. fixture는 `save()`를 거치지 않으므로 `slugify`로 만든 slug를 직접 적습니다.
- 같은 제목의 교육을 동시에 저장하면 둘 다 같은 slug를 골라 한쪽이 DB 고유 제약 오류를 받습니다. 교육은 admin에서 가끔 만들기 때문에 받아들입니다. 문제가 되면 재시도를 추가합니다.
- slug를 바꿔야 할 일이 생기면 기존 URL을 새 URL로 넘겨주는 방법을 함께 정해야 합니다.
