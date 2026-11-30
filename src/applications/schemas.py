from drf_spectacular.utils import OpenApiResponse, extend_schema

from applications.serializers import ApplicationSerializer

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
