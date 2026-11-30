# 0015. API 문서: 운영은 staff 전용, Swagger UI 정적 파일은 직접 서빙

- 상태: 승인
- 날짜: 2026-11-30

## 맥락

- [ADR 0002](0002-ssr-templates-with-drf-api.md)에서 drf-spectacular로 OpenAPI 스키마와 Swagger UI를 만들기로 했습니다(#3).
- 스키마는 API의 경로, 파라미터, 요청·응답 형식을 모두 보여 줍니다. 관리자 신청 API(#10)가 생기면 관리자용 경로와 필드(이메일, 관리자 메모)도 드러납니다. OWASP 계열 가이드는 문서 경로를 인증 뒤에 두거나 운영에서 끄라고 권합니다.
- drf-spectacular의 기본 설정은 Swagger UI 스크립트를 jsDelivr CDN의 `swagger-ui-dist@latest`에서 불러옵니다. 버전이 고정되지 않은 외부 스크립트가 우리 도메인에서 실행됩니다.
- 같은 도메인에 admin 로그인 쿠키가 있습니다. 외부 스크립트가 바뀌면 관리자 권한으로 요청을 보낼 수 있습니다.

## 결정

**접근 권한**

- 스키마는 `/api/schema/`, Swagger UI는 `/api/docs/`입니다.
- 개발·테스트 설정에서는 로그인 없이 엽니다(drf-spectacular 기본값).
- 운영(`production`)에서는 drf-spectacular의 `SERVE_PERMISSIONS`를 `IsAdminUser`로 바꿔 staff만 엽니다. 익명 사용자와 일반 사용자는 403을 받습니다. 운영 문서가 필요하면 admin에 로그인한 뒤 봅니다.

**Swagger UI 정적 파일**

- `drf-spectacular[sidecar]`로 Swagger UI 정적 파일을 앱의 정적 파일로 서빙합니다. 버전은 `uv.lock`에 고정되고, Nginx가 `/static/`으로 서빙합니다.

**문서 작성 규칙**

- 스키마 생성 경고·오류와 OpenAPI 검증은 테스트(`spectacular --validate --fail-on-warn`)로 확인해, 문제가 생기면 `make check`가 실패합니다.
- API마다 `@extend_schema`로 요약, 설명, 오류 응답을 적습니다. 이 프로젝트는 docstring을 쓰지 않으므로 뷰 docstring 대신 데코레이터를 씁니다.
- 데코레이터는 앱의 `schemas.py`에 두고 `api.py`에서 import해 붙입니다. 예시와 오류 응답이 늘어도 `api.py`에는 요청 처리만 남습니다.
- 앱 내부 레이어에 `schemas`를 더합니다: `api` · `admin` · `tasks` · `receivers` · `views` · `urls` → `schemas` → `serializers` → `services` → `models`([ADR 0013](0013-model-queries-and-serializers.md)의 레이어 목록을 넓힙니다). import-linter로 강제합니다.
- 요약이 없는 API가 생기면 테스트가 실패합니다. 새 API는 만드는 PR에서 문서도 함께 적습니다.

## 검토한 대안

- **운영에서도 공개**: 설정이 가장 단순하지만, 관리자 API가 생기면 관리자용 경로와 필드가 누구에게나 드러납니다.
- **운영에서 문서 경로를 등록하지 않음(404)**: 노출이 가장 적지만, 설정값에 따라 URL을 조건부로 등록해야 합니다. Django에는 이런 URL 설정을 테스트하는 공식 방법이 없어 URL 모듈을 다시 불러오는 우회가 필요하고, 운영에서 staff도 문서를 볼 수 없습니다.
- **CDN 주소에 버전 고정**: 패키지가 늘지 않지만, 외부 CDN이 응답하는 스크립트를 우리 도메인에서 그대로 실행하는 점은 같습니다.
- **`Makefile`에 `spectacular --fail-on-warn` 추가**: 효과는 같지만 승인이 필요한 파일을 바꿔야 하고, 테스트가 같은 일을 합니다.

## 결과

- 운영에서 문서 경로가 있다는 사실은 403으로 드러나지만, 내용은 staff만 봅니다.
- drf-spectacular는 뷰를 import할 때 `SERVE_PERMISSIONS`를 읽습니다. 그래서 test settings로 도는 pytest로는 운영 권한을 검증할 수 없습니다. 이 설정을 바꿀 때는 production settings로 직접 확인합니다.
- 정적 파일 패키지 하나가 늘어납니다. Swagger UI 버전은 `uv lock --upgrade-package drf-spectacular-sidecar`로 올립니다.
- `/api/docs/`는 인터넷 연결 없이도 열립니다.
