import json
import logging
from typing import TYPE_CHECKING

import gspread
from django.conf import settings
from django.utils import timezone
from gspread.exceptions import SpreadsheetNotFound
from gspread.utils import ValueInputOption

if TYPE_CHECKING:
    from collections.abc import Sequence

    from gspread.worksheet import Worksheet

    from applications.models import Application

logger = logging.getLogger(__name__)

SCOPES = ("https://www.googleapis.com/auth/spreadsheets",)
REQUEST_TIMEOUT_SECONDS = 5
HEADER = (
    "접수 시각",
    "교육",
    "이름",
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


class SheetsExportError(Exception):
    pass


def sheets_export_enabled() -> bool:
    return bool(settings.GOOGLE_SERVICE_ACCOUNT_JSON and settings.GOOGLE_SHEETS_SPREADSHEET_ID)


def export_to_new_worksheet(applications: Sequence[Application]) -> Worksheet:
    rows = [list(HEADER), *(application_row(application) for application in applications)]
    try:
        credentials = json.loads(settings.GOOGLE_SERVICE_ACCOUNT_JSON)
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
    except (SpreadsheetNotFound, PermissionError) as error:
        message = (
            "스프레드시트를 열 수 없습니다. GOOGLE_SHEETS_SPREADSHEET_ID를 확인하고, "
            f"서비스 계정({credentials['client_email']})에 편집자로 공유하세요."
        )
        raise SheetsExportError(message) from error
    except Exception as error:
        logger.exception("Google Sheets 내보내기 실패")
        raise SheetsExportError(UNAVAILABLE_MESSAGE) from error
    return worksheet


def application_row(application: Application) -> list[str]:
    return [
        f"{timezone.localtime(application.created_at):%Y-%m-%d %H:%M}",
        application.course.title,
        application.name,
        application.email,
        application.postal_code,
        application.address,
        application.address_detail,
        application.contact_date.isoformat(),
        application.get_status_display(),
        application.admin_memo,
    ]
