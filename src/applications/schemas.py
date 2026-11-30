from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view

from applications.serializers import (
    AdminApplicationFilterSerializer,
    AdminApplicationSerializer,
    ApplicationSerializer,
)

FORBIDDEN_FOR_NON_STAFF = OpenApiResponse(
    description="로그인하지 않았거나 staff가 아니거나, 변경 요청에 CSRF 토큰이 없습니다."
)
INVALID_ADMIN_FILTER = OpenApiResponse(
    description="필터 값이 잘못됐습니다. 키는 파라미터 이름입니다."
)
APPLICATION_NOT_FOUND = OpenApiResponse(description="없는 신청입니다.")

application_create_schema = extend_schema(
    summary="교육 신청",
    description=(
        "공개된 교육에 신청을 접수합니다. 같은 교육에는 같은 이메일로 한 번만 신청할 수 있습니다."
    ),
    responses={
        201: ApplicationSerializer,
        400: OpenApiResponse(
            description="검증 오류입니다. 키는 필드 이름이고 값은 오류 메시지 목록입니다."
        ),
        429: OpenApiResponse(
            description="같은 IP의 요청이 너무 많습니다. Retry-After 초 뒤에 다시 보냅니다."
        ),
    },
)

admin_application_list_schema = extend_schema(
    summary="신청 목록(관리자)",
    description=(
        "staff만 씁니다. 상태·교육·접수일·연락 가능 날짜로 거르고, "
        "`search`로 이름·이메일을 찾습니다. 기본 정렬은 최근 접수 순이고 "
        "`ordering`으로 바꿉니다. 한 페이지에 20개씩 반환합니다."
    ),
    parameters=[AdminApplicationFilterSerializer],
    responses={
        200: AdminApplicationSerializer,
        400: INVALID_ADMIN_FILTER,
        403: FORBIDDEN_FOR_NON_STAFF,
        404: OpenApiResponse(description="범위를 벗어난 페이지입니다."),
    },
)

admin_application_detail_schema = extend_schema_view(
    patch=extend_schema(
        summary="신청 상태·메모 수정(관리자)",
        description="staff만 씁니다. `status`와 `admin_memo`만 바꿀 수 있습니다.",
        responses={
            200: AdminApplicationSerializer,
            400: OpenApiResponse(description="상태 값이 잘못됐습니다."),
            403: FORBIDDEN_FOR_NON_STAFF,
            404: APPLICATION_NOT_FOUND,
        },
    ),
    delete=extend_schema(
        summary="신청 삭제(관리자)",
        description="staff만 씁니다.",
        responses={204: None, 403: FORBIDDEN_FOR_NON_STAFF, 404: APPLICATION_NOT_FOUND},
    ),
)
