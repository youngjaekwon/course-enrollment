# 0019. 관리자 신청 API: 세션 인증만 받고, 필터는 serializer로 검증

- 상태: 승인, 인증과 권한은 대체됨 ([0036](0036-admin-api-model-permissions.md)), 검색과 정렬 방식은 대체됨 ([0037](0037-list-filter-input.md)), 로그인하지 않은 요청의 응답 코드는 대체됨 ([0040](0040-manage-access-401-and-page-permissions.md))
- 날짜: 2026-11-30

## 맥락

- 지금 신청 관리 화면은 Django admin(#9)입니다. 직접 만든 관리자 화면은 요구사항이 아닙니다.
- 그래도 Google Sheets 내보내기(#19)를 API로 부를 수 있고, 여유가 생기면 관리자 전용 페이지(#24)를 직접 만들 수 있어 관리자 API를 둡니다.
- 관리자 전용 페이지는 같은 도메인의 Django 템플릿에서 `fetch`로 API를 부릅니다([ADR 0002](0002-ssr-templates-with-drf-api.md)). staff는 admin 로그인으로 이미 세션 쿠키를 갖고 있습니다.
- DRF 기본 인증은 세션과 HTTP Basic입니다. Basic을 열어 두면 아이디와 비밀번호를 요청마다 보내는 경로가 하나 더 생깁니다.
- 목록은 상태·교육·연락 가능 날짜 필터, 이름·이메일 검색, 정렬, 페이지네이션이 필요합니다. Google Sheets 내보내기(#19)도 같은 필터 조건을 씁니다.
- DRF에는 검색(`SearchFilter`)과 정렬(`OrderingFilter`)이 들어 있지만, 필드 값으로 거르는 필터는 없습니다.
- 페이지를 나누는 목록은 고유한 값으로 끝나는 정렬이 필요합니다([ADR 0014](0014-api-pagination.md)). `OrderingFilter`는 요청한 필드로만 정렬하므로, 연락 가능 날짜처럼 같은 값이 많은 필드로 정렬하면 페이지 사이에서 항목이 겹치거나 빠질 수 있습니다.

## 결정

**경로와 식별자**

- `GET /api/admin/applications/`, `PATCH`·`DELETE /api/admin/applications/{public_id}/`입니다. 신청은 `public_id`(uuid7)로 가리킵니다([ADR 0011](0011-external-identifiers.md)).
- `PATCH`는 `status`와 `admin_memo`만 바꿉니다. 신청자가 낸 값은 읽기 전용입니다.

**인증과 권한**

- 관리자 API는 `SessionAuthentication`만 받고 `IsAdminUser`(staff)만 허용합니다. 로그인하지 않은 사용자와 일반 사용자는 403을 받습니다.
- 세션 인증이므로 `PATCH`·`DELETE`에는 CSRF 토큰이 필요합니다.
- 프로젝트 기본 인증 설정은 그대로 둡니다. 공개 API의 동작을 바꾸지 않기 위해서입니다.

**필터·검색·정렬**

- 필터 파라미터는 serializer(`AdminApplicationFilterSerializer`)로 검증합니다. `status`, `course`(slug), `contact_date_from`, `contact_date_to`(둘 다 포함)를 받고, 잘못된 값은 파라미터별 400 오류로 돌려줍니다. 빈 값은 조건이 없는 것으로 봅니다.
- 같은 serializer를 `@extend_schema(parameters=...)`에 넘겨 API 문서의 쿼리 파라미터를 만듭니다.
- 검색은 `SearchFilter`로 `search`를 받아 이름·이메일에서 대소문자 없이 찾습니다.
- 정렬은 `OrderingFilter`로 `ordering`에 `created_at`, `contact_date`, `name`을 받습니다. 어떤 정렬이든 끝에 `-id`를 붙여, 값이 같으면 최근 신청이 먼저 오게 합니다.
- 기본 정렬은 `Application.Meta.ordering = ("-created_at", "-id")`입니다([ADR 0013](0013-model-queries-and-serializers.md)).

## 검토한 대안

- **관리자 API 없이 Django admin만 사용**: 지금 화면에는 충분하고 코드가 가장 적습니다. 하지만 내보내기를 API로 부르거나 관리자 페이지를 직접 만들 때 같은 필터를 다시 구현해야 합니다.
- **django-filter**: 필터 정의가 짧고 문서 파라미터도 자동으로 만듭니다. 하지만 필터 세 개를 위해 의존성이 하나 늘고, 검증 오류 형식과 문서화 방식이 프로젝트의 다른 입력 검증(serializer)과 달라집니다. 필터가 많아지거나 여러 API에서 복잡한 조건을 쓰게 되면 다시 검토합니다.
- **`get_queryset`에서 쿼리 파라미터를 직접 읽기**: 코드는 짧지만 잘못된 값의 검증과 오류 형식을 직접 만들어야 하고, API 문서에 파라미터를 따로 적어야 합니다.
- **연락 가능 날짜를 한 날짜로만 거르기**: 단순하지만 "이번 주에 연락할 신청"처럼 기간으로 보는 경우를 못 합니다. 기간 필터는 시작일과 종료일을 같게 주면 하루만 볼 수 있습니다.
- **세션과 Basic 인증 모두 허용(DRF 기본값)**: 스크립트에서 부르기 쉽지만 지금은 쓰는 곳이 없고, 비밀번호를 매 요청에 보내는 경로가 생깁니다.

## 결과

- 화면(#24)은 같은 도메인에서 CSRF 토큰을 헤더(`X-CSRFToken`)에 넣어 변경 요청을 보내야 합니다.
- 서버 간 호출이나 스크립트가 관리자 API를 써야 하면 토큰 인증을 따로 정해야 합니다.
- 내보내기(#19)는 목록 API와 같은 필터 serializer와 검색·정렬 설정을 다시 씁니다.
- 목록 조회는 페이지네이션 2번(건수, 페이지)과 세션·사용자 조회 2번으로 요청마다 쿼리 4번입니다. 교육을 `select_related`로 함께 가져오므로 신청 수가 늘어도 같습니다.
- 정렬과 OFFSET에 쓰는 인덱스는 따로 두지 않았습니다. 신청이 많아져 목록이 느려지면 `created_at` 인덱스나 cursor 방식을 다시 봅니다.
