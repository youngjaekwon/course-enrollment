from typing import TYPE_CHECKING
from unittest.mock import ANY, Mock

import pytest
from django.urls import reverse
from gspread.exceptions import APIError, SpreadsheetNotFound

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.test import Client
    from pytest_django.fixtures import Settings

    from applications.models import Application
    from courses.models import Course
    from tests.exports.fakes import FakeSpreadsheet

EXPORT_URL = reverse("exports:api-sheets")
DECEMBER_CONTACTS = "contact_date_from=2026-12-01&contact_date_to=2026-12-31"
HEADER = [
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
]


def forbidden_api_error() -> APIError:
    response = Mock()
    response.json.return_value = {
        "error": {"code": 403, "message": "The caller does not have permission"}
    }
    return APIError(response)


@pytest.mark.django_db
def test_filtered_applications_are_written_to_new_tab_as_plain_text(
    staff_client: Client,
    course: Course,
    make_application: Callable[..., Application],
    google_sheet: FakeSpreadsheet,
) -> None:
    make_application(course, "a@example.com", name="=1+1", status="REVIEWING", admin_memo="메모")
    make_application(course, "b@example.com", name="이영희", status="REVIEWING")
    make_application(course, "c@example.com", name="박민수", status="RECEIVED")

    staff_client.post(f"{EXPORT_URL}?{DECEMBER_CONTACTS}&status=REVIEWING&ordering=name")

    [worksheet] = google_sheet.worksheets
    assert worksheet.title.startswith("신청 ")
    assert worksheet.size == (3, len(HEADER))
    assert worksheet.value_input_option == "RAW"
    assert google_sheet.connected_as == google_sheet.service_account_email
    assert google_sheet.scopes == ["https://www.googleapis.com/auth/spreadsheets"]
    assert google_sheet.timeout is not None
    assert worksheet.rows == [
        HEADER,
        [
            ANY,
            "파이썬 입문",
            "=1+1",
            "a@example.com",
            "06236",
            ANY,
            "",
            "2026-12-15",
            "확인중",
            "메모",
        ],
        [
            ANY,
            "파이썬 입문",
            "이영희",
            "b@example.com",
            "06236",
            ANY,
            "",
            "2026-12-15",
            "확인중",
            "",
        ],
    ]


@pytest.mark.django_db
@pytest.mark.parametrize("service_account_key", ["{not json", "[]", '{"type": "service_account"}'])
def test_invalid_service_account_key_is_reported(
    staff_client: Client, settings: Settings, service_account_key: str
) -> None:
    settings.GOOGLE_SERVICE_ACCOUNT_KEY = service_account_key
    settings.GOOGLE_SHEETS_SPREADSHEET_ID = "spreadsheet-id"

    response = staff_client.post(f"{EXPORT_URL}?{DECEMBER_CONTACTS}")

    assert response.status_code == 502
    assert "GOOGLE_SERVICE_ACCOUNT_JSON" in response.json()["detail"]


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("step", "error"),
    [
        ("open_error", SpreadsheetNotFound()),
        ("open_error", PermissionError()),
        ("add_error", forbidden_api_error()),
    ],
    ids=["not-found", "not-shared", "shared-as-viewer"],
)
def test_spreadsheet_not_editable_asks_to_share_with_service_account(
    staff_client: Client, google_sheet: FakeSpreadsheet, step: str, error: Exception
) -> None:
    setattr(google_sheet, step, error)

    response = staff_client.post(f"{EXPORT_URL}?{DECEMBER_CONTACTS}")

    assert response.status_code == 502
    detail = response.json()["detail"]
    assert "편집자로 공유하세요" in detail
    assert google_sheet.service_account_email in detail


@pytest.mark.django_db
def test_failed_write_removes_new_tab_and_asks_to_retry(
    staff_client: Client, google_sheet: FakeSpreadsheet, caplog: pytest.LogCaptureFixture
) -> None:
    google_sheet.write_error = TimeoutError("read timed out")

    response = staff_client.post(f"{EXPORT_URL}?{DECEMBER_CONTACTS}")

    assert response.status_code == 502
    assert response.json() == {
        "detail": "Google Sheets에 쓰지 못했습니다. 잠시 후 다시 시도하세요."
    }
    assert google_sheet.worksheets == []
    assert "Google Sheets 내보내기 실패" in caplog.text
