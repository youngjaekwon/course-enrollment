import csv
import json
from http import HTTPStatus
from typing import TYPE_CHECKING

import gspread
import structlog
from django.conf import settings
from django.utils import timezone
from google.auth.exceptions import TransportError
from gspread.exceptions import APIError, SpreadsheetNotFound
from gspread.utils import ValueInputOption

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from _typeshed import SupportsWrite
    from gspread.worksheet import Worksheet

    from applications.models import Application

logger = structlog.get_logger(__name__)

SCOPES = ("https://www.googleapis.com/auth/spreadsheets",)
SHEETS_EXPORT_ENABLE_HINT = (
    "GOOGLE_SERVICE_ACCOUNT_JSON과 GOOGLE_SHEETS_SPREADSHEET_ID를 설정하면 켜집니다."
)
REQUEST_TIMEOUT_SECONDS = 5
HEADER = (
    "접수 시각",
    "교육",
    "이름",
    "전화번호",
    "이메일",
    "우편번호",
    "주소",
    "상세 주소",
    "연락 가능 날짜",
    "상태",
    "관리자 메모",
)
INVALID_CREDENTIALS_MESSAGE = (
    "GOOGLE_SERVICE_ACCOUNT_JSON이 서비스 계정 키 JSON 형식이 아닙니다. "
    "Google Cloud에서 받은 키 파일 내용을 한 줄로 넣었는지 확인하세요."
)
UNAVAILABLE_MESSAGE = "Google Sheets에 쓰지 못했습니다. 잠시 후 다시 시도하세요."
SPREADSHEET_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


class SheetsExportError(Exception):
    pass


class SheetsUnavailableError(SheetsExportError):
    pass


def sheets_export_enabled() -> bool:
    return bool(settings.GOOGLE_SERVICE_ACCOUNT_KEY and settings.GOOGLE_SHEETS_SPREADSHEET_ID)


def export_to_new_worksheet(applications: Sequence[Application]) -> Worksheet:
    rows = [list(HEADER), *(application_row(application) for application in applications)]
    try:
        credentials = json.loads(settings.GOOGLE_SERVICE_ACCOUNT_KEY)
        client = gspread.service_account_from_dict(credentials, scopes=SCOPES)
    except (ValueError, AttributeError) as error:
        raise SheetsExportError(INVALID_CREDENTIALS_MESSAGE) from error
    client.set_timeout(REQUEST_TIMEOUT_SECONDS)
    try:
        spreadsheet = client.open_by_key(settings.GOOGLE_SHEETS_SPREADSHEET_ID)
        worksheet = spreadsheet.add_worksheet(
            title=f"신청 {timezone.localtime():%Y-%m-%d %H:%M:%S}", rows=len(rows), cols=len(HEADER)
        )
        try:
            worksheet.update(rows, value_input_option=ValueInputOption.raw)
        except Exception:
            spreadsheet.del_worksheet(worksheet)
            raise
    except Exception as error:
        if spreadsheet_not_editable(error):
            message = (
                "스프레드시트에 쓸 수 없습니다. GOOGLE_SHEETS_SPREADSHEET_ID를 확인하고, "
                f"서비스 계정({credentials['client_email']})에 편집자로 공유하세요."
            )
            raise SheetsExportError(message) from error
        logger.exception("sheets_export_failed")
        if temporarily_unavailable(error):
            raise SheetsUnavailableError(UNAVAILABLE_MESSAGE) from error
        raise SheetsExportError(UNAVAILABLE_MESSAGE) from error
    return worksheet


def spreadsheet_not_editable(error: Exception) -> bool:
    forbidden = isinstance(error, APIError) and error.code == HTTPStatus.FORBIDDEN
    return forbidden or isinstance(error, (SpreadsheetNotFound, PermissionError))


def temporarily_unavailable(error: Exception) -> bool:
    if isinstance(error, APIError):
        status = error.response.status_code
        return (
            status == HTTPStatus.TOO_MANY_REQUESTS
            or status >= HTTPStatus.INTERNAL_SERVER_ERROR
            or worksheet_title_taken(error)
        )
    return isinstance(error, (OSError, TransportError))


def worksheet_title_taken(error: APIError) -> bool:
    bad_request = error.response.status_code == HTTPStatus.BAD_REQUEST
    return bad_request and "already exists" in error.error["message"]


def application_row(application: Application) -> list[str]:
    return [
        f"{timezone.localtime(application.created_at):%Y-%m-%d %H:%M}",
        application.course.title,
        application.name,
        application.phone,
        application.email,
        application.postal_code,
        application.address,
        application.address_detail,
        application.contact_date.isoformat(),
        application.get_status_display(),
        application.admin_memo,
    ]


def write_csv(applications: Iterable[Application], out: SupportsWrite[str]) -> None:
    writer = csv.writer(out)
    writer.writerow(HEADER)
    for application in applications:
        writer.writerow(as_spreadsheet_text(value) for value in application_row(application))


def as_spreadsheet_text(value: str) -> str:
    return f"'{value}" if value.startswith(SPREADSHEET_FORMULA_PREFIXES) else value
