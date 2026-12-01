# 0036. API 인증과 관리자 권한: 기본 인증은 세션 하나, 관리자 뷰마다 필요한 모델 권한을 확인

- 상태: 승인
- 날짜: 2026-12-01

## 맥락

- [ADR 0019](0019-admin-application-api.md)는 관리자 API만 `SessionAuthentication`으로 좁히고 프로젝트 기본 인증 설정은 그대로 두었습니다. [ADR 0027](0027-shared-common-package.md)도 이 결정을 따라 전역 기본값 대신 `AdminAPIView`에 인증 설정을 두었습니다.
- 그래서 공개 API(교육, 신청)에는 DRF 기본값인 세션과 HTTP Basic이 걸려 있었습니다. `Authorization: Basic` 헤더를 붙이면 비밀번호가 맞을 때 200, 틀릴 때 403을 받아, throttle 없이 staff 비밀번호를 대입해 볼 수 있었습니다. 요청마다 비밀번호 해시도 계산합니다(#90).
- 관리자 API는 `IsAdminUser`로 staff 여부만 봤습니다. Django admin은 모델 권한을 확인하므로, 신청 권한 없이 교육만 관리하는 staff도 API로는 신청자 개인정보를 CSV로 받고 신청을 지울 수 있었습니다(#87).
- DRF의 `DjangoModelPermissions`는 HTTP 메서드를 뷰 모델의 권한에 대응시킵니다. `GET`에는 권한을 요구하지 않고 `POST`는 `add`로 봅니다. 관리자 API에는 `POST`로 상태를 바꾸거나 지우는 일괄 처리가 있고, 신청을 읽어 내보내기 기록을 만드는 내보내기도 있어서 이 대응이 맞지 않습니다. 또 권한을 확인하려고 `get_queryset()`을 부르므로, 필터 검증 오류가 권한 오류보다 먼저 나옵니다.

## 결정

**인증**

- `DEFAULT_AUTHENTICATION_CLASSES`를 `SessionAuthentication` 하나로 둡니다. 공개 API와 관리자 API 모두 세션만 받고 `Authorization` 헤더는 보지 않습니다.
- `AdminAPIView`에 있던 인증 설정은 지웁니다.

**권한**

- 관리자 뷰는 `required_permissions`에 HTTP 메서드별로 필요한 모델 권한을 적습니다. `AdminAPIView`는 `IsAdminUser`와 함께 `HasRequiredPermissions`로 이 권한을 모두 가졌는지 확인합니다.
- `HEAD`는 `GET`과 같은 권한을 봅니다. 적지 않은 메서드는 `OPTIONS`를 포함해 staff여도 403입니다. 뷰에 메서드를 추가하면서 권한을 빠뜨리면 열리지 않고 막힙니다.
- 권한은 Django admin에서 같은 일을 할 때 필요한 권한과 맞춥니다.

| API | 필요한 권한 |
|---|---|
| 신청 목록, 상태별 건수, CSV 내보내기 | `applications.view_application` |
| 신청 수정, 일괄 상태 변경 | `applications.change_application` |
| 신청 삭제, 일괄 삭제 | `applications.delete_application` |
| Google Sheets 내보내기 | `applications.view_application`, `exports.add_sheetsexport` |
| 내보내기 기록 목록, 결과 조회 | `exports.view_sheetsexport` |

- Google Sheets 내보내기는 신청을 읽어 공유 스프레드시트에 쓰므로, 내보내기 기록을 만들 권한과 함께 신청을 볼 권한도 요구합니다.

## 검토한 대안

- **Basic 인증을 남기고 throttle 걸기**: 스크립트에서 부르기 쉽지만 지금 쓰는 곳이 없고, 비밀번호를 요청마다 보내는 경로와 해시 계산 부하가 그대로 남습니다. 서버 간 호출이 필요해지면 토큰 인증을 따로 정합니다.
- **`DjangoModelPermissions`에 `GET`의 view 권한을 더한 하위 클래스**: DRF 기본 기능이지만, 위 맥락처럼 일괄 처리와 내보내기는 메서드 대응이 맞지 않아 뷰마다 예외를 두어야 합니다.
- **`DEFAULT_PERMISSION_CLASSES`로 전역 적용**: 공개 API마다 권한 예외를 적어야 하고, 관리자 뷰의 권한 기준이 설정 파일과 뷰로 나뉩니다.
- **change 권한이 있으면 조회도 허용(Django admin의 `has_view_permission`)**: admin과 완전히 같아지지만, 여러 권한 중 하나만 있어도 되는 규칙이 하나 더 생깁니다. 지금은 적은 권한을 모두 가져야 하는 규칙 하나로 둡니다.

## 결과

- 공개 API에 Basic 헤더를 붙여도 비밀번호와 상관없이 같은 응답을 받습니다. API 문서의 보안 스키마에는 `basicAuth`가 빠지고 `cookieAuth`만 남습니다.
- 관리자 API를 쓰려면 계정이나 그룹에 위 모델 권한이 있어야 합니다. admin과 달리 change 권한만으로는 목록을 볼 수 없으므로 view 권한을 함께 줍니다.
- 관리자 API 요청마다 사용자 권한과 그룹 권한을 조회하는 쿼리가 2번 늘어, 신청 목록은 요청마다 쿼리 6번입니다.
