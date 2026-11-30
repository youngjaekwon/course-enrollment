from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    inline_serializer,
)
from rest_framework import serializers

from applications.serializers import AdminApplicationFilterSerializer

sheets_export_schema = extend_schema(
    summary="신청 목록을 Google Sheets로 내보내기(관리자)",
    description=(
        "staff만 씁니다. 목록 API와 같은 쿼리 파라미터로 거른 신청 전체를 "
        "설정된 스프레드시트의 새 탭에 씁니다. 값은 수식으로 해석하지 않고 글자 그대로 씁니다."
    ),
    parameters=[
        AdminApplicationFilterSerializer,
        OpenApiParameter("search", str, description="이름·이메일 검색어입니다."),
        OpenApiParameter(
            "ordering", str, description="`created_at`, `contact_date`, `name`. `-`는 역순입니다."
        ),
    ],
    request=None,
    responses={
        201: inline_serializer(
            "SheetsExport",
            fields={
                "title": serializers.CharField(),
                "url": serializers.URLField(),
                "count": serializers.IntegerField(),
            },
        ),
        400: OpenApiResponse(description="필터 값이 잘못됐습니다. 키는 파라미터 이름입니다."),
        403: OpenApiResponse(
            description="로그인하지 않았거나 staff가 아니거나, CSRF 토큰이 없습니다."
        ),
        404: OpenApiResponse(description="Google Sheets 연동이 설정되지 않았습니다."),
        502: OpenApiResponse(
            description=(
                "Google Sheets에 쓰지 못했습니다. `detail`에 고칠 방법이나 다시 시도할지 적습니다."
            )
        ),
    },
)
