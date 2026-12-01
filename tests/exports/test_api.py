import csv
import datetime as dt
import io
import re
import uuid
import zoneinfo
from typing import TYPE_CHECKING
from unittest.mock import ANY

import pytest
from django.contrib.auth.models import Permission
from django.urls import reverse
from kombu.exceptions import OperationalError

from applications.models import Application
from exports.models import SheetsExport
from exports.tasks import write_sheets_export

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.contrib.auth.models import User
    from django.test import Client
    from pytest_django.fixtures import Settings

    from courses.models import Course
    from tests.exports.fakes import FakeSpreadsheet

EXPORT_URL = reverse("exports:api-sheets")
CSV_URL = reverse("exports:api-csv")
HISTORY_URL = reverse("exports:api-sheets-list")
DECEMBER_CONTACTS = "contact_date_from=2026-12-01&contact_date_to=2026-12-31"
ADMIN_LIST_URL = reverse("applications:api-admin-list")
SEOUL = zoneinfo.ZoneInfo("Asia/Seoul")


def export_detail_url(public_id: object) -> str:
    return reverse("exports:api-sheets-detail", args=[public_id])


@pytest.mark.django_db
def test_staff_export_is_accepted_and_result_has_new_tab_link(
    staff_client: Client,
    course: Course,
    make_application: Callable[..., Application],
    google_sheet: FakeSpreadsheet,
) -> None:
    make_application(course, "a@example.com", status="REVIEWING")
    make_application(course, "b@example.com", status="RECEIVED")

    accepted = staff_client.post(f"{EXPORT_URL}?{DECEMBER_CONTACTS}&status=REVIEWING")
    result = staff_client.get(accepted["Location"])

    assert accepted.status_code == 202
    assert accepted.json() == {
        "public_id": ANY,
        "status": "QUEUED",
        "application_count": 1,
        "worksheet_title": "",
        "worksheet_url": "",
        "error": "",
        "created_at": ANY,
    }
    assert accepted["Location"] == export_detail_url(accepted.json()["public_id"])
    [worksheet] = google_sheet.worksheets
    assert result.json() == accepted.json() | {
        "status": "SUCCEEDED",
        "worksheet_title": worksheet.title,
        "worksheet_url": worksheet.url,
    }


@pytest.mark.django_db
def test_export_is_not_kept_when_task_queue_is_down(
    staff_client: Client, google_sheet: FakeSpreadsheet, monkeypatch: pytest.MonkeyPatch
) -> None:
    def queue_down(*_args: object) -> None:
        message = "Error 111 connecting to redis:6379. Connection refused."
        raise OperationalError(message)

    monkeypatch.setattr(write_sheets_export, "delay", queue_down)

    with pytest.raises(OperationalError):
        staff_client.post(f"{EXPORT_URL}?{DECEMBER_CONTACTS}")

    assert not SheetsExport.objects.exists()
    assert google_sheet.worksheets == []


@pytest.mark.django_db
def test_history_shows_link_of_succeeded_and_reason_of_failed_newest_first(
    staff_client: Client,
) -> None:
    succeeded = SheetsExport.objects.create(
        status="SUCCEEDED",
        application_count=3,
        worksheet_title="신청 2026-12-01 10:00:00",
        worksheet_url="https://docs.google.com/spreadsheets/d/sheet/edit#gid=1",
    )
    failed = SheetsExport.objects.create(
        status="FAILED", application_count=2, error="스프레드시트에 편집 권한이 없습니다."
    )

    response = staff_client.get(HISTORY_URL)

    assert response.status_code == 200
    assert response.json()["results"] == [
        {
            "public_id": str(failed.public_id),
            "status": "FAILED",
            "application_count": 2,
            "worksheet_title": "",
            "worksheet_url": "",
            "error": "스프레드시트에 편집 권한이 없습니다.",
            "created_at": ANY,
        },
        {
            "public_id": str(succeeded.public_id),
            "status": "SUCCEEDED",
            "application_count": 3,
            "worksheet_title": "신청 2026-12-01 10:00:00",
            "worksheet_url": "https://docs.google.com/spreadsheets/d/sheet/edit#gid=1",
            "error": "",
            "created_at": ANY,
        },
    ]


@pytest.mark.django_db
def test_history_is_paged_by_twenty(staff_client: Client) -> None:
    for count in range(21):
        SheetsExport.objects.create(application_count=count)

    first_page = staff_client.get(HISTORY_URL).json()
    second_page = staff_client.get(HISTORY_URL, {"page": 2}).json()

    assert first_page["count"] == 21
    assert [each["application_count"] for each in first_page["results"]] == list(range(20, 0, -1))
    assert [each["application_count"] for each in second_page["results"]] == [0]


@pytest.mark.django_db
def test_unknown_export_result_is_not_found(staff_client: Client) -> None:
    response = staff_client.get(export_detail_url(uuid.uuid7()))

    assert response.status_code == 404


@pytest.mark.django_db
@pytest.mark.parametrize("unset", ["GOOGLE_SERVICE_ACCOUNT_KEY", "GOOGLE_SHEETS_SPREADSHEET_ID"])
def test_export_is_not_found_when_sheets_is_not_configured(
    staff_client: Client, settings: Settings, google_sheet: FakeSpreadsheet, unset: str
) -> None:
    setattr(settings, unset, "")

    response = staff_client.post(f"{EXPORT_URL}?{DECEMBER_CONTACTS}")

    assert response.status_code == 404
    assert "Google Sheets 연동이 설정되지 않았습니다" in response.json()["detail"]
    assert google_sheet.worksheets == []


@pytest.mark.django_db
def test_anonymous_user_must_log_in_and_non_staff_user_is_forbidden_from_exports(
    client: Client, django_user_model: type[User], google_sheet: FakeSpreadsheet
) -> None:
    export = SheetsExport.objects.create(application_count=0)
    result_url = export_detail_url(export.public_id)
    csv_url = f"{CSV_URL}?{DECEMBER_CONTACTS}"

    def statuses() -> list[int]:
        responses = [
            client.post(EXPORT_URL),
            client.get(result_url),
            client.get(HISTORY_URL),
            client.get(csv_url),
        ]
        return [response.status_code for response in responses]

    anonymous = statuses()
    client.force_login(django_user_model.objects.create_user("member"))
    member = statuses()

    assert anonymous == [401, 401, 401, 401]
    assert member == [403, 403, 403, 403]
    assert google_sheet.worksheets == []


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("endpoint", "required_permission"),
    [
        (("post", f"{EXPORT_URL}?{DECEMBER_CONTACTS}"), "view_application"),
        (("post", f"{EXPORT_URL}?{DECEMBER_CONTACTS}"), "add_sheetsexport"),
        (("get", None), "view_sheetsexport"),
        (("get", HISTORY_URL), "view_sheetsexport"),
        (("get", f"{CSV_URL}?{DECEMBER_CONTACTS}"), "view_application"),
    ],
    ids=["export-applications", "export-record", "result", "history", "csv"],
)
def test_staff_without_required_model_permission_cannot_export_or_see_results(
    staff_client: Client,
    staff_user: User,
    google_sheet: FakeSpreadsheet,
    endpoint: tuple[str, str | None],
    required_permission: str,
) -> None:
    method, url = endpoint
    export = SheetsExport.objects.create(application_count=0)
    staff_user.user_permissions.remove(Permission.objects.get(codename=required_permission))

    response = getattr(staff_client, method)(url or export_detail_url(export.public_id))

    assert response.status_code == 403
    assert google_sheet.worksheets == []
    assert SheetsExport.objects.count() == 1


@pytest.mark.django_db
@pytest.mark.parametrize(
    "query",
    [
        "",
        "status=RECEIVED",
        "created_from=2026-11-01",
        "contact_date_to=2026-12-31",
        "created_from=2026-11-01&contact_date_to=2026-12-31",
    ],
    ids=["no-filter", "no-period", "created-from-only", "contact-to-only", "mixed-ends"],
)
@pytest.mark.parametrize(("method", "url"), [("post", EXPORT_URL), ("get", CSV_URL)])
def test_export_without_complete_period_is_rejected(
    staff_client: Client, google_sheet: FakeSpreadsheet, query: str, method: str, url: str
) -> None:
    response = getattr(staff_client, method)(f"{url}?{query}")

    assert response.status_code == 400
    [message] = response.json()["non_field_errors"]
    assert "기간이 필요합니다" in message
    assert google_sheet.worksheets == []


@pytest.mark.django_db
def test_created_period_exports_same_applications_as_list(
    staff_client: Client,
    course: Course,
    make_application: Callable[..., Application],
    google_sheet: FakeSpreadsheet,
) -> None:
    created_days = {
        "전날": (11, 29),
        "첫날": (11, 30),
        "마지막 날": (12, 1),
        "다음 날": (12, 2),
    }
    for name, (month, day) in created_days.items():
        applied = make_application(course, f"{month}-{day}@example.com", name=name)
        created_at = dt.datetime(2026, month, day, 9, 0, tzinfo=SEOUL)
        Application.objects.filter(pk=applied.pk).update(created_at=created_at)
    query = "created_from=2026-11-30&created_to=2026-12-01"

    listed = staff_client.get(f"{ADMIN_LIST_URL}?{query}").json()["results"]
    staff_client.post(f"{EXPORT_URL}?{query}")

    [worksheet] = google_sheet.worksheets
    exported_names = [row[2] for row in worksheet.rows[1:]]
    assert exported_names == [each["name"] for each in listed] == ["마지막 날", "첫날"]


@pytest.mark.django_db
def test_staff_downloads_filtered_applications_as_csv_without_sheets_configured(
    staff_client: Client,
    settings: Settings,
    course: Course,
    make_application: Callable[..., Application],
) -> None:
    settings.GOOGLE_SERVICE_ACCOUNT_KEY = ""
    make_application(course, "a@example.com", name="김철수", status="REVIEWING")
    make_application(course, "b@example.com", name="이영희", status="REVIEWING")
    make_application(course, "c@example.com", name="박민수", status="RECEIVED")

    response = staff_client.get(f"{CSV_URL}?{DECEMBER_CONTACTS}&status=REVIEWING&ordering=name")

    assert response.status_code == 200
    assert response["Content-Type"] == "text/csv; charset=utf-8"
    assert re.fullmatch(
        r'attachment; filename="applications-\d{8}-\d{6}\.csv"', response["Content-Disposition"]
    )
    content = response.content.decode()
    assert content.startswith("\ufeff")
    rows = list(csv.reader(io.StringIO(content.removeprefix("\ufeff"))))
    assert [row[2] for row in rows] == ["이름", "김철수", "이영희"]


@pytest.mark.django_db
def test_csv_request_accepting_only_csv_gets_file_or_json_error(staff_client: Client) -> None:
    accept_csv = {"Accept": "text/csv"}

    downloaded = staff_client.get(f"{CSV_URL}?{DECEMBER_CONTACTS}", headers=accept_csv)
    rejected = staff_client.get(CSV_URL, headers=accept_csv)

    assert downloaded.status_code == 200
    assert rejected.status_code == 400
    assert "non_field_errors" in rejected.json()
