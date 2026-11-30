import datetime as dt
import zoneinfo
from typing import TYPE_CHECKING

import pytest
from django.urls import reverse

from applications.models import Application

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.contrib.auth.models import User
    from django.test import Client
    from pytest_django.fixtures import Settings

    from courses.models import Course
    from tests.exports.fakes import FakeSpreadsheet

EXPORT_URL = reverse("exports:api-sheets")
DECEMBER_CONTACTS = "contact_date_from=2026-12-01&contact_date_to=2026-12-31"
ADMIN_LIST_URL = reverse("applications:api-admin-list")
SEOUL = zoneinfo.ZoneInfo("Asia/Seoul")


@pytest.mark.django_db
def test_staff_export_responds_with_new_tab_and_exported_count(
    staff_client: Client,
    course: Course,
    make_application: Callable[..., Application],
    google_sheet: FakeSpreadsheet,
) -> None:
    make_application(course, "a@example.com", status="REVIEWING")
    make_application(course, "b@example.com", status="RECEIVED")

    response = staff_client.post(f"{EXPORT_URL}?{DECEMBER_CONTACTS}&status=REVIEWING")

    assert response.status_code == 201
    [worksheet] = google_sheet.worksheets
    assert response.json() == {"title": worksheet.title, "url": worksheet.url, "count": 1}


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
def test_anonymous_and_non_staff_users_cannot_export(
    client: Client, django_user_model: type[User], google_sheet: FakeSpreadsheet
) -> None:
    anonymous = client.post(EXPORT_URL)
    client.force_login(django_user_model.objects.create_user("member"))
    member = client.post(EXPORT_URL)

    assert (anonymous.status_code, member.status_code) == (403, 403)
    assert google_sheet.worksheets == []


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
def test_export_without_complete_period_is_rejected(
    staff_client: Client, google_sheet: FakeSpreadsheet, query: str
) -> None:
    response = staff_client.post(f"{EXPORT_URL}?{query}")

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
