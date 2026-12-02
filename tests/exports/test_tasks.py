import datetime as dt
from typing import TYPE_CHECKING
from unittest.mock import Mock

import pytest
from celery.signals import task_retry
from django.urls import reverse
from django.utils import timezone
from django_celery_beat.models import PeriodicTask
from google.auth.exceptions import TransportError
from gspread.exceptions import APIError, SpreadsheetNotFound
from structlog.testing import capture_logs

from exports.models import SheetsExport, SheetsExportStatus
from exports.tasks import fail_unfinished_sheets_exports, write_sheets_export

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from django.test import Client
    from pytest_django.fixtures import Settings

    from applications.models import Application
    from courses.models import Course
    from tests.exports.fakes import FakeSpreadsheet

EXPORT_URL = reverse("exports:api-sheets")
DECEMBER_CONTACTS = "contact_date_from=2026-12-01&contact_date_to=2026-12-31"
RETRY_MESSAGE = "Google Sheets에 쓰지 못했습니다. 잠시 후 다시 시도하세요."
UNFINISHED_MESSAGE = "30분 안에 끝나지 않았습니다. 다시 내보내세요."
SEOUL_10AM_IN_UTC = dt.datetime(2026, 12, 1, 1, 0, tzinfo=dt.UTC)
RETRY_WAIT = "retry_waits_a_second"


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


@pytest.fixture
def retry_waits_a_second(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    clock = [SEOUL_10AM_IN_UTC]
    monkeypatch.setattr(timezone, "now", lambda: clock[0])

    def wait(**_: object) -> None:
        clock[0] += dt.timedelta(seconds=1)

    task_retry.connect(wait, weak=False, dispatch_uid=RETRY_WAIT)
    yield
    task_retry.disconnect(dispatch_uid=RETRY_WAIT)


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
@pytest.mark.usefixtures("application", "retry_waits_a_second")
def test_exports_in_same_second_are_written_to_separate_tabs(
    staff_client: Client, google_sheet: FakeSpreadsheet
) -> None:
    staff_client.post(f"{EXPORT_URL}?{DECEMBER_CONTACTS}")
    staff_client.post(f"{EXPORT_URL}?{DECEMBER_CONTACTS}")

    assert set(SheetsExport.objects.values_list("status", flat=True)) == {
        SheetsExportStatus.SUCCEEDED
    }
    assert [worksheet.title for worksheet in google_sheet.worksheets] == [
        "신청 2026-12-01 10:00:00",
        "신청 2026-12-01 10:00:01",
    ]


@pytest.mark.django_db
def test_application_deleted_while_export_was_queued_is_skipped(
    course: Course,
    application: Application,
    make_application: Callable[..., Application],
    google_sheet: FakeSpreadsheet,
) -> None:
    deleted = make_application(course, "kim@example.com")
    export = SheetsExport.objects.create(application_count=2)
    application_ids = [application.pk, deleted.pk]
    deleted.delete()

    write_sheets_export.delay(export.pk, application_ids)

    export.refresh_from_db()
    [worksheet] = google_sheet.worksheets
    assert [row[4] for row in worksheet.rows[1:]] == [application.email]
    assert (export.status, export.application_count) == (SheetsExportStatus.SUCCEEDED, 1)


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


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("status", "age", "expected"),
    [
        (SheetsExportStatus.QUEUED, dt.timedelta(minutes=29), (SheetsExportStatus.QUEUED, "")),
        (
            SheetsExportStatus.QUEUED,
            dt.timedelta(minutes=31),
            (SheetsExportStatus.FAILED, UNFINISHED_MESSAGE),
        ),
        (SheetsExportStatus.SUCCEEDED, dt.timedelta(days=1), (SheetsExportStatus.SUCCEEDED, "")),
    ],
    ids=["still-running", "unfinished", "succeeded"],
)
def test_export_unfinished_for_30_minutes_fails_and_asks_to_export_again(
    status: SheetsExportStatus, age: dt.timedelta, expected: tuple[str, str]
) -> None:
    export = SheetsExport.objects.create(status=status, application_count=1)
    SheetsExport.objects.filter(pk=export.pk).update(created_at=timezone.now() - age)

    fail_unfinished_sheets_exports.delay()

    export.refresh_from_db()
    assert (export.status, export.error) == expected


@pytest.mark.django_db
def test_unfinished_export_scan_is_scheduled_every_10_minutes() -> None:
    scan = PeriodicTask.objects.select_related("interval").get(
        task=fail_unfinished_sheets_exports.name
    )

    assert scan.enabled
    assert scan.interval is not None
    assert (scan.interval.every, scan.interval.period) == (10, "minutes")
