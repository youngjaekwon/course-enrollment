from typing import TYPE_CHECKING
from unittest.mock import Mock

import pytest
from django.urls import reverse
from google.auth.exceptions import TransportError
from gspread.exceptions import APIError, SpreadsheetNotFound
from structlog.testing import capture_logs

from exports.models import SheetsExport, SheetsExportStatus
from exports.tasks import write_sheets_export

if TYPE_CHECKING:
    from django.test import Client
    from pytest_django.fixtures import Settings

    from applications.models import Application
    from tests.exports.fakes import FakeSpreadsheet

EXPORT_URL = reverse("exports:api-sheets")
DECEMBER_CONTACTS = "contact_date_from=2026-12-01&contact_date_to=2026-12-31"
RETRY_MESSAGE = "Google Sheets에 쓰지 못했습니다. 잠시 후 다시 시도하세요."


class TokenRequestTimeoutError(TransportError):
    def __init__(self) -> None:
        Exception.__init__(self, "token request timed out")


def api_error(status: int) -> APIError:
    response = Mock(status_code=status)
    response.json.return_value = {"error": {"code": status, "message": "Google API 오류"}}
    return APIError(response)


def export_applications(client: Client) -> SheetsExport:
    client.post(f"{EXPORT_URL}?{DECEMBER_CONTACTS}")
    return SheetsExport.objects.get()


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("step", "error"),
    [
        ("add_errors", api_error(429)),
        ("open_errors", api_error(503)),
        ("open_errors", TokenRequestTimeoutError()),
        ("write_errors", TimeoutError("read timed out")),
    ],
    ids=["rate-limited", "server-error", "auth-timeout", "write-timeout"],
)
def test_temporary_google_error_is_retried_until_sheet_is_written(
    staff_client: Client,
    application: Application,
    google_sheet: FakeSpreadsheet,
    step: str,
    error: Exception,
) -> None:
    getattr(google_sheet, step).append(error)

    export = export_applications(staff_client)

    [worksheet] = google_sheet.worksheets
    assert [row[4] for row in worksheet.rows[1:]] == [application.email]
    assert (export.status, export.worksheet_url) == (SheetsExportStatus.SUCCEEDED, worksheet.url)


@pytest.mark.django_db
def test_export_fails_and_leaves_no_tab_when_retries_run_out(
    staff_client: Client, google_sheet: FakeSpreadsheet
) -> None:
    attempts = (write_sheets_export.max_retries or 0) + 1
    google_sheet.write_errors.extend(TimeoutError("read timed out") for _ in range(attempts))

    export = export_applications(staff_client)

    assert (export.status, export.error) == (SheetsExportStatus.FAILED, RETRY_MESSAGE)
    assert google_sheet.worksheets == []


@pytest.mark.django_db
@pytest.mark.parametrize("service_account_key", ["{not json", "[]", '{"type": "service_account"}'])
def test_invalid_service_account_key_fails_export_with_fix(
    staff_client: Client, settings: Settings, service_account_key: str
) -> None:
    settings.GOOGLE_SERVICE_ACCOUNT_KEY = service_account_key
    settings.GOOGLE_SHEETS_SPREADSHEET_ID = "spreadsheet-id"

    export = export_applications(staff_client)

    assert export.status == SheetsExportStatus.FAILED
    assert "GOOGLE_SERVICE_ACCOUNT_JSON" in export.error


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("step", "error"),
    [
        ("open_errors", SpreadsheetNotFound()),
        ("open_errors", PermissionError()),
        ("add_errors", api_error(403)),
    ],
    ids=["not-found", "not-shared", "shared-as-viewer"],
)
def test_spreadsheet_not_editable_fails_without_retry_and_asks_to_share(
    staff_client: Client, google_sheet: FakeSpreadsheet, step: str, error: Exception
) -> None:
    getattr(google_sheet, step).append(error)

    export = export_applications(staff_client)

    assert export.status == SheetsExportStatus.FAILED
    assert "편집자로 공유하세요" in export.error
    assert google_sheet.service_account_email in export.error
    assert google_sheet.worksheets == []


@pytest.mark.django_db
def test_unexpected_google_error_removes_new_tab_and_fails_without_retry(
    staff_client: Client, google_sheet: FakeSpreadsheet
) -> None:
    google_sheet.write_errors.append(api_error(400))

    with capture_logs() as logs:
        export = export_applications(staff_client)

    assert (export.status, export.error) == (SheetsExportStatus.FAILED, RETRY_MESSAGE)
    assert google_sheet.worksheets == []
    assert ("sheets_export_failed", "error") in [(log["event"], log["log_level"]) for log in logs]
