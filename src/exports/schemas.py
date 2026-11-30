from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema

from applications.constants import FORBIDDEN_FOR_NON_STAFF
from exports.serializers import ExportFilterSerializer, SheetsExportSerializer

sheets_export_schema = extend_schema(
    summary="신청 목록을 Google Sheets로 내보내기(관리자)",
    description=(
        "staff만 씁니다. 목록 API와 같은 쿼리 파라미터로 거른 신청 전체를 "
        "설정된 스프레드시트의 새 탭에 씁니다. 값은 수식으로 해석하지 않고 글자 그대로 씁니다. "
        "접수일(`created_from`, `created_to`) 또는 연락 가능 날짜"
        "(`contact_date_from`, `contact_date_to`) 중 한 기간의 "
        "시작일과 종료일을 함께 보내야 합니다. "
        "시트에는 작업 큐에서 쓰고, 요청은 바로 202로 끝납니다. "
        "결과는 `Location` 헤더의 주소나 Django admin에서 확인합니다. "
        "Google의 일시 오류(429, 5xx, 시간 초과)는 작업이 자동으로 다시 시도합니다."
    ),
    parameters=[
        ExportFilterSerializer,
        OpenApiParameter("search", str, description="이름·이메일 검색어입니다."),
        OpenApiParameter(
            "ordering", str, description="`created_at`, `contact_date`, `name`. `-`는 역순입니다."
        ),
    ],
    request=None,
    responses={
        202: SheetsExportSerializer,
        400: OpenApiResponse(
            description=(
                "필터 값이 잘못됐거나 기간이 없습니다. 키는 파라미터 이름이고, "
                "기간이 없으면 `non_field_errors`에 이유를 적습니다."
            )
        ),
        403: FORBIDDEN_FOR_NON_STAFF,
        404: OpenApiResponse(description="Google Sheets 연동이 설정되지 않았습니다."),
    },
)

sheets_export_detail_schema = extend_schema(
    summary="Google Sheets 내보내기 결과(관리자)",
    description=(
        "staff만 씁니다. `status`가 `QUEUED`면 아직 쓰는 중이거나 다시 시도하는 중입니다. "
        "`SUCCEEDED`면 `worksheet_url`에 시트 링크가, `FAILED`면 `error`에 고칠 방법이나 "
        "다시 시도할지가 있습니다."
    ),
    responses={
        200: SheetsExportSerializer,
        403: FORBIDDEN_FOR_NON_STAFF,
        404: OpenApiResponse(description="없는 내보내기입니다."),
    },
)
