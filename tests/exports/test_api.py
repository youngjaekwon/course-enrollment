import json
from typing import TYPE_CHECKING
from unittest.mock import ANY

import gspread
import pytest
from django.urls import reverse
from gspread.exceptions import SpreadsheetNotFound

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from django.contrib.auth.models import User
    from django.test import Client
    from pytest_django.fixtures import Settings

    from applications.models import Application
    from courses.models import Course

EXPORT_URL = reverse("exports:api-sheets")
SPREADSHEET_ID = "spreadsheet-id"
SERVICE_ACCOUNT_EMAIL = "exporter@project.iam.gserviceaccount.com"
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


class FakeWorksheet:
    def __init__(self, title: str, rows: int, cols: int) -> None:
        self.title = title
        self.size = (rows, cols)
        self.url = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit#gid=1"
        self.rows: list[list[str]] = []
        self.value_input_option: str | None = None
        self.write_error: Exception | None = None

    def update(self, values: list[list[str]], *, value_input_option: str | None = None) -> None:
        if self.write_error:
            raise self.write_error
        self.rows = values
        self.value_input_option = value_input_option


class FakeSpreadsheet:
    def __init__(self) -> None:
        self.worksheets: list[FakeWorksheet] = []
        self.client_email: str | None = None
        self.scopes: list[str] = []
        self.timeout: float | None = None
        self.open_error: Exception | None = None
        self.write_error: Exception | None = None

    def add_worksheet(self, title: str, rows: int, cols: int) -> FakeWorksheet:
        worksheet = FakeWorksheet(title, rows, cols)
        worksheet.write_error = self.write_error
        self.worksheets.append(worksheet)
        return worksheet

    def del_worksheet(self, worksheet: FakeWorksheet) -> None:
        self.worksheets.remove(worksheet)


class FakeClient:
    def __init__(self, spreadsheet: FakeSpreadsheet) -> None:
        self.spreadsheet = spreadsheet

    def set_timeout(self, timeout: float) -> None:
        self.spreadsheet.timeout = timeout

    def open_by_key(self, key: str) -> FakeSpreadsheet:
        if self.spreadsheet.open_error:
            raise self.spreadsheet.open_error
        assert key == SPREADSHEET_ID
        return self.spreadsheet


@pytest.fixture
def google_sheet(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> FakeSpreadsheet:
    spreadsheet = FakeSpreadsheet()
    settings.GOOGLE_SERVICE_ACCOUNT_JSON = json.dumps(
        {"type": "service_account", "client_email": SERVICE_ACCOUNT_EMAIL}
    )
    settings.GOOGLE_SHEETS_SPREADSHEET_ID = SPREADSHEET_ID

    def connect(info: dict[str, str], scopes: Sequence[str]) -> FakeClient:
        spreadsheet.client_email = info["client_email"]
        spreadsheet.scopes = list(scopes)
        return FakeClient(spreadsheet)

    monkeypatch.setattr(gspread, "service_account_from_dict", connect)
    return spreadsheet


@pytest.mark.django_db
def test_staff_exports_filtered_applications_to_new_tab_as_plain_text(
    staff_client: Client,
    course: Course,
    make_application: Callable[..., Application],
    google_sheet: FakeSpreadsheet,
) -> None:
    make_application(course, "a@example.com", name="=1+1", status="REVIEWING", admin_memo="메모")
    make_application(course, "b@example.com", name="이영희", status="REVIEWING")
    make_application(course, "c@example.com", name="박민수", status="RECEIVED")

    response = staff_client.post(f"{EXPORT_URL}?status=REVIEWING&ordering=name")

    assert response.status_code == 201
    [worksheet] = google_sheet.worksheets
    assert response.json() == {"title": worksheet.title, "url": worksheet.url, "count": 2}
    assert worksheet.title.startswith("신청 ")
    assert worksheet.size == (3, len(HEADER))
    assert worksheet.value_input_option == "RAW"
    assert google_sheet.client_email == SERVICE_ACCOUNT_EMAIL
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
@pytest.mark.parametrize("unset", ["GOOGLE_SERVICE_ACCOUNT_JSON", "GOOGLE_SHEETS_SPREADSHEET_ID"])
def test_export_is_not_found_when_sheets_is_not_configured(
    staff_client: Client, settings: Settings, google_sheet: FakeSpreadsheet, unset: str
) -> None:
    setattr(settings, unset, "")

    response = staff_client.post(EXPORT_URL)

    assert response.status_code == 404
    assert "Google Sheets 연동이 설정되지 않았습니다" in response.json()["detail"]
    assert google_sheet.worksheets == []


@pytest.mark.django_db
@pytest.mark.parametrize("service_account_json", ["{not json", "[]", '{"type": "service_account"}'])
def test_invalid_service_account_json_is_reported(
    staff_client: Client, settings: Settings, service_account_json: str
) -> None:
    settings.GOOGLE_SERVICE_ACCOUNT_JSON = service_account_json
    settings.GOOGLE_SHEETS_SPREADSHEET_ID = SPREADSHEET_ID

    response = staff_client.post(EXPORT_URL)

    assert response.status_code == 502
    assert "GOOGLE_SERVICE_ACCOUNT_JSON" in response.json()["detail"]


@pytest.mark.django_db
@pytest.mark.parametrize("open_error", [PermissionError(), SpreadsheetNotFound()])
def test_unopenable_spreadsheet_is_reported_with_service_account_to_share(
    staff_client: Client, google_sheet: FakeSpreadsheet, open_error: Exception
) -> None:
    google_sheet.open_error = open_error

    response = staff_client.post(EXPORT_URL)

    assert response.status_code == 502
    assert SERVICE_ACCOUNT_EMAIL in response.json()["detail"]


@pytest.mark.django_db
def test_failed_write_removes_new_tab_and_asks_to_retry(
    staff_client: Client, google_sheet: FakeSpreadsheet, caplog: pytest.LogCaptureFixture
) -> None:
    google_sheet.write_error = TimeoutError("read timed out")

    response = staff_client.post(EXPORT_URL)

    assert response.status_code == 502
    assert response.json() == {
        "detail": "Google Sheets에 쓰지 못했습니다. 잠시 후 다시 시도하세요."
    }
    assert google_sheet.worksheets == []
    assert "Google Sheets 내보내기 실패" in caplog.text


@pytest.mark.django_db
def test_anonymous_and_non_staff_users_cannot_export(
    client: Client, django_user_model: type[User], google_sheet: FakeSpreadsheet
) -> None:
    anonymous = client.post(EXPORT_URL)
    client.force_login(django_user_model.objects.create_user("member"))
    member = client.post(EXPORT_URL)

    assert (anonymous.status_code, member.status_code) == (403, 403)
    assert google_sheet.worksheets == []
