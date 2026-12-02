# 0058. 화면이 가리키는 다른 앱의 주소는 의존 방향을 따지지 않음

- 상태: 승인
- 날짜: 2026-12-02

## 맥락

- 앱 사이 의존 방향은 `config` → `notifications`, `exports` → `applications` → `courses` → `common`이고, import-linter가 Python import로 강제합니다([ADR 0003](0003-app-structure-and-data-model.md), [ADR 0027](0027-shared-common-package.md)).
- 화면은 흐름을 따라 다른 앱의 주소로 이어집니다. 이 중 의존 방향과 반대인 곳이 있습니다.
  - 교육 목록·소개 템플릿의 "신청하기"는 `{% url 'applications:apply' %}`를 씁니다(courses → applications). 교육 목록 JS도 신청 주소를 만듭니다.
  - 신청 관리 템플릿의 CSV 다운로드는 `{% url 'exports:api-csv' %}`를 씁니다(applications → exports). 신청 관리 JS도 내보내기 API와 내보내기 기록 주소를 씁니다.
- import-linter는 템플릿의 `{% url %}`과 JS의 주소 문자열을 보지 않습니다. 가드닝(#127)에서 이 어긋남을 찾았습니다.

## 결정

- 템플릿의 `{% url %}`과 JS의 주소 문자열이 다른 앱을 가리키는 것은 의존 방향 규칙의 예외로 둡니다. 의존 방향은 Python import에만 적용합니다.
- 다른 앱의 주소는 이름이 있는 URL(`{% url 'app:name' %}`)로 씁니다. 템플릿이 그린 링크가 있으면 JS는 그 `href`를 읽어 씁니다.

## 검토한 대안

- **주소를 뷰가 context로 넘기기**: 템플릿은 다른 앱 이름을 모르게 되지만, 뷰가 `reverse('applications:apply')`를 부르므로 Python import 수준의 의존은 그대로입니다. 화면마다 context가 늘어납니다.
- **신청 화면을 `courses`로, CSV 다운로드를 `applications`로 옮기기**: 방향은 맞지만, 앱이 맡은 도메인과 모델이 섞입니다([ADR 0003](0003-app-structure-and-data-model.md)).
- **템플릿과 JS의 주소도 검사하기**: import-linter는 템플릿과 JS를 읽지 않으므로 검사를 따로 만들어야 합니다. 화면 흐름은 원래 앱을 넘나들기 때문에 막을 이유가 없습니다.

## 결과

- 화면 사이의 링크는 앱 구조와 상관없이 사용자 흐름대로 둡니다.
- 다른 앱의 URL 이름을 바꾸면 그 이름을 쓰는 템플릿이 렌더링할 때 `NoReverseMatch`로 실패합니다. 화면 테스트가 이를 잡습니다.
- JS에 적은 주소 문자열은 검사로 잡히지 않습니다. 주소를 바꿀 때는 `src/*/static`에서 그 주소를 찾아 함께 고칩니다.
