from drf_spectacular.utils import (
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
    inline_serializer,
)
from rest_framework import serializers

from applications.models import ApplicationStatus
from applications.serializers import (
    BULK_APPLICATION_LIMIT,
    AdminApplicationBulkStatusSerializer,
    AdminApplicationCountFilterSerializer,
    AdminApplicationFilterSerializer,
    AdminApplicationSelectionSerializer,
    AdminApplicationSerializer,
    ApplicationSerializer,
)
from common.schemas import (
    FORBIDDEN_WITHOUT_PERMISSION,
    INVALID_FILTER,
    NOT_LOGGED_IN,
    PAGE_OUT_OF_RANGE,
)

APPLICATION_NOT_FOUND = OpenApiResponse(description="없는 신청입니다.")
INVALID_SELECTION = OpenApiResponse(
    description=(
        f"값이 잘못됐거나, 신청을 고르지 않았거나 {BULK_APPLICATION_LIMIT}개보다 많이 골랐거나, "
        "없는 신청이 있습니다. 없는 신청은 `public_ids` 안의 순서(0부터)를 키로 알려 줍니다. "
        "하나라도 잘못되면 아무것도 바꾸지 않습니다."
    )
)
STATUS_COUNTS = inline_serializer(
    "ApplicationStatusCounts",
    fields={
        "total": serializers.IntegerField(),
        **{each: serializers.IntegerField() for each in ApplicationStatus.values},
    },
)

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
        "`search`로 이름·이메일·전화번호를 찾습니다. 기본 정렬은 최근 접수 순이고 "
        "`ordering`으로 바꿉니다. 한 페이지에 20개씩 반환하고 `page_size`로 50개를 고릅니다."
    ),
    parameters=[AdminApplicationFilterSerializer],
    responses={
        200: AdminApplicationSerializer,
        400: INVALID_FILTER,
        401: NOT_LOGGED_IN,
        403: FORBIDDEN_WITHOUT_PERMISSION,
        404: PAGE_OUT_OF_RANGE,
    },
)

admin_application_status_counts_schema = extend_schema(
    summary="상태별 신청 건수(관리자)",
    description=(
        "staff만 씁니다. 목록 API와 같은 조건(교육·접수일·연락 가능 날짜·`search`)을 적용한 "
        "상태별 건수와 전체 건수입니다. `status`와 `ordering`은 보내도 무시합니다."
    ),
    parameters=[AdminApplicationCountFilterSerializer],
    responses={
        200: STATUS_COUNTS,
        400: INVALID_FILTER,
        401: NOT_LOGGED_IN,
        403: FORBIDDEN_WITHOUT_PERMISSION,
    },
)

admin_application_bulk_status_schema = extend_schema(
    summary="신청 상태 일괄 변경(관리자)",
    description="staff만 씁니다. 고른 신청을 한꺼번에 같은 상태로 바꿉니다.",
    request=AdminApplicationBulkStatusSerializer,
    responses={
        204: None,
        400: INVALID_SELECTION,
        401: NOT_LOGGED_IN,
        403: FORBIDDEN_WITHOUT_PERMISSION,
    },
)

admin_application_bulk_delete_schema = extend_schema(
    summary="신청 일괄 삭제(관리자)",
    description="staff만 씁니다. 고른 신청을 한꺼번에 지웁니다.",
    request=AdminApplicationSelectionSerializer,
    responses={
        204: None,
        400: INVALID_SELECTION,
        401: NOT_LOGGED_IN,
        403: FORBIDDEN_WITHOUT_PERMISSION,
    },
)

admin_application_detail_schema = extend_schema_view(
    patch=extend_schema(
        summary="신청 상태·메모 수정(관리자)",
        description=(
            "staff만 씁니다. `status`와 `admin_memo`만 바꿀 수 있습니다. "
            "메모가 바뀌면 `admin_memo_updated_at`이 그 시각으로 바뀝니다. "
            "줄바꿈 문자(CRLF, LF)만 다른 메모는 바뀌지 않은 것으로 봅니다."
        ),
        responses={
            200: AdminApplicationSerializer,
            400: OpenApiResponse(description="상태 값이 잘못됐습니다."),
            401: NOT_LOGGED_IN,
            403: FORBIDDEN_WITHOUT_PERMISSION,
            404: APPLICATION_NOT_FOUND,
        },
    ),
    delete=extend_schema(
        summary="신청 삭제(관리자)",
        description="staff만 씁니다.",
        responses={
            204: None,
            401: NOT_LOGGED_IN,
            403: FORBIDDEN_WITHOUT_PERMISSION,
            404: APPLICATION_NOT_FOUND,
        },
    ),
)
