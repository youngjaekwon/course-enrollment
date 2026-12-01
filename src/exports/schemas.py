from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema

from common.schemas import FORBIDDEN_WITHOUT_PERMISSION, PAGE_OUT_OF_RANGE
from exports.serializers import ExportFilterSerializer, SheetsExportSerializer

EXPORT_PARAMETERS: list[OpenApiParameter | type[ExportFilterSerializer]] = [
    ExportFilterSerializer,
    OpenApiParameter("search", str, description="이름·이메일·전화번호 검색어입니다."),
    OpenApiParameter(
        "ordering", str, description="`created_at`, `contact_date`, `name`. `-`는 역순입니다."
    ),
]
PERIOD_REQUIRED = (
    "접수일(`created_from`, `created_to`) 또는 연락 가능 날짜"
    "(`contact_date_from`, `contact_date_to`) 중 한 기간의 "
    "시작일과 종료일을 함께 보내야 합니다."
)
INVALID_EXPORT_FILTER = OpenApiResponse(
    description=(
        "필터 값이 잘못됐거나 기간이 없습니다. 키는 파라미터 이름이고, "
        "기간이 없으면 `non_field_errors`에 이유를 적습니다."
    )
)

sheets_export_schema = extend_schema(
    summary="신청 목록을 Google Sheets로 내보내기(관리자)",
    description=(
        "staff만 씁니다. 목록 API와 같은 쿼리 파라미터로 거른 신청 전체를 "
        "설정된 스프레드시트의 새 탭에 씁니다. 값은 수식으로 해석하지 않고 글자 그대로 씁니다. "
        f"{PERIOD_REQUIRED} "
        "시트에는 작업 큐에서 쓰고, 요청은 바로 202로 끝납니다. "
        "결과는 `Location` 헤더의 주소나 Django admin에서 확인합니다. "
        "Google의 일시 오류(429, 5xx, 시간 초과)는 작업이 자동으로 다시 시도합니다."
    ),
    parameters=EXPORT_PARAMETERS,
    request=None,
    responses={
        202: SheetsExportSerializer,
        400: INVALID_EXPORT_FILTER,
        403: FORBIDDEN_WITHOUT_PERMISSION,
        404: OpenApiResponse(description="Google Sheets 연동이 설정되지 않았습니다."),
    },
)

sheets_export_list_schema = extend_schema(
    summary="Google Sheets 내보내기 기록(관리자)",
    description=(
        "staff만 씁니다. 최근 내보내기 순으로 한 페이지에 20개씩 반환합니다. "
        "각 항목은 내보내기 결과 API의 응답과 같습니다."
    ),
    responses={
        200: SheetsExportSerializer,
        403: FORBIDDEN_WITHOUT_PERMISSION,
        404: PAGE_OUT_OF_RANGE,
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
        403: FORBIDDEN_WITHOUT_PERMISSION,
        404: OpenApiResponse(description="없는 내보내기입니다."),
    },
)

csv_export_schema = extend_schema(
    summary="신청 목록을 CSV로 내려받기(관리자)",
    description=(
        "staff만 씁니다. Google Sheets 연동과 상관없이 쓸 수 있습니다. "
        "목록 API와 같은 쿼리 파라미터로 거른 신청 전체를 UTF-8(BOM 포함) CSV 파일로 내려줍니다. "
        f"{PERIOD_REQUIRED} "
        "`=`, `+`, `-`, `@`, 탭, CR로 시작하는 값은 "
        "엑셀이 수식으로 실행하지 않도록 앞에 `'`를 붙입니다. "
        "오류 응답은 `Accept` 헤더와 상관없이 JSON입니다."
    ),
    parameters=EXPORT_PARAMETERS,
    responses={
        (200, "text/csv"): OpenApiTypes.STR,
        400: INVALID_EXPORT_FILTER,
        403: FORBIDDEN_WITHOUT_PERMISSION,
    },
)
