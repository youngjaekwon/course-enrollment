# 0027. 앱이 함께 쓰는 코드: 의존 방향 맨 아래의 `common` 패키지

- 상태: 승인, 관리자 API 인증 설정의 위치는 대체됨 ([0036](0036-admin-api-model-permissions.md))
- 날짜: 2026-11-30

## 맥락

- 관리자 API는 세션 인증과 staff 권한만 받습니다([ADR 0019](0019-admin-application-api.md)). 이 설정이 신청 목록·수정 뷰와 내보내기 결과 조회 뷰에 따로 적혀 있었습니다. 새 관리자 뷰가 하나라도 빠뜨리면 공개 API의 기본 인증과 권한이 적용됩니다(#55).
- 특정 도메인에 속하지 않는 정의가 여러 앱에 똑같이 들어 있었습니다. 관리자 API의 403 응답 문서는 `applications`와 `exports`에, 페이지 범위를 벗어난 404 응답 문서는 `courses`와 `applications`에 있었습니다. 외부 식별자 `public_id` 필드([ADR 0011](0011-external-identifiers.md))는 신청과 내보내기 기록 모델에 같은 정의로 있었습니다. 한쪽만 바꾸면 앱마다 규칙이 달라집니다.
- DRF에는 여러 뷰에 인증·권한을 함께 거는 전용 기능이 없습니다. 문서는 전역 기본값, 뷰마다 속성, 직접 만든 기반 클래스(custom base class)를 안내합니다.
- 공통 코드를 한 앱에 두면, 다른 앱이 그 앱의 도메인과 상관없는 코드 때문에 그 앱을 import합니다. 앱은 `config`를 import할 수 없습니다([ADR 0003](0003-app-structure-and-data-model.md)).

## 결정

- 두 앱 이상이 쓰고 특정 도메인에 속하지 않는 코드는 `src/common/` 패키지에 둡니다. 추상 모델만 두고 테이블이나 admin이 없으므로 Django 앱으로 등록하지 않습니다.
- `common`은 의존 방향의 맨 아래입니다: `config` → `notifications`, `exports` → `applications` → `courses` → `common`. `common`은 어떤 앱도 import하지 않습니다.
- `common` 안도 앱과 같은 레이어(`api` → `schemas` → `models`)를 따릅니다. 두 규칙 모두 import-linter로 강제합니다.
- 처음 옮기는 것은 위 맥락의 세 가지입니다: 관리자 API 기반 클래스(`AdminAPIView`, DRF의 custom base class 방식), 403·404 응답 문서, `public_id`를 가진 추상 모델입니다.
- 한 앱만 쓰는 코드는 일반적인 코드여도 `common`에 미리 옮기지 않습니다. 두 앱 이상이 쓰게 될 때 옮깁니다.

## 검토한 대안

- **전역 기본값(`DEFAULT_AUTHENTICATION_CLASSES`, `DEFAULT_PERMISSION_CLASSES`)**: 관리자 뷰에 설정을 적지 않아도 되지만, 공개 API의 인증 방식과 API 문서(`basicAuth`)가 바뀌고 ADR 0019의 "기본 인증 설정은 그대로 둔다"를 뒤집습니다.
- **공통 코드를 쓰는 앱 중 하나에 두기**: 패키지가 늘지 않지만, 다른 앱이 도메인과 상관없는 코드 때문에 그 앱에 의존합니다.
- **앱마다 같은 정의를 따로 두기**: 앱 사이 의존이 없지만, 한쪽만 바뀌어도 검사에서 잡히지 않습니다.
- **`config`에 두기**: `config`는 의존 방향의 맨 위라서 앱이 import할 수 없습니다.

## 결과

- 관리자 뷰는 `AdminAPIView`를 상속하는 것만으로 ADR 0019의 인증·권한을 따릅니다. 상속을 빠뜨리는 것은 검사로 막지 못하므로, 익명·일반 사용자가 403을 받는지 테스트로 확인합니다.
- 모델이 `PublicIdModel`을 상속해도 필드 정의가 같아서 마이그레이션은 생기지 않습니다.
- ADR 0003의 의존 방향에 `common`을 더합니다.
- `common`은 어디서나 import할 수 있어 무엇이든 모이기 쉽습니다. 도메인 규칙과 한 앱만 쓰는 코드는 두지 않습니다.
