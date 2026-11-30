from typing import TYPE_CHECKING

import pytest
from django.urls import reverse

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.contrib.auth.models import User
    from django.test import Client
    from pytest_django.fixtures import Settings

    from applications.models import Application
    from courses.models import Course
    from tests.exports.fakes import FakeSpreadsheet

EXPORT_URL = reverse("exports:api-sheets")


@pytest.mark.django_db
def test_staff_export_responds_with_new_tab_and_exported_count(
    staff_client: Client,
    course: Course,
    make_application: Callable[..., Application],
    google_sheet: FakeSpreadsheet,
) -> None:
    make_application(course, "a@example.com", status="REVIEWING")
    make_application(course, "b@example.com", status="RECEIVED")

    response = staff_client.post(f"{EXPORT_URL}?status=REVIEWING")

    assert response.status_code == 201
    [worksheet] = google_sheet.worksheets
    assert response.json() == {"title": worksheet.title, "url": worksheet.url, "count": 1}


@pytest.mark.django_db
@pytest.mark.parametrize("unset", ["GOOGLE_SERVICE_ACCOUNT_KEY", "GOOGLE_SHEETS_SPREADSHEET_ID"])
def test_export_is_not_found_when_sheets_is_not_configured(
    staff_client: Client, settings: Settings, google_sheet: FakeSpreadsheet, unset: str
) -> None:
    setattr(settings, unset, "")

    response = staff_client.post(EXPORT_URL)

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
