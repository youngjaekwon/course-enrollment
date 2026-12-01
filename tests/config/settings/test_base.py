import base64
import secrets
from typing import TYPE_CHECKING

import pytest
from django.urls import reverse
from django.views.debug import SafeExceptionReporterFilter

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.contrib.auth.models import User
    from django.test import Client

    from courses.models import Course

COURSE_LIST_URL = reverse("courses:api-list")


def basic_credentials(username: str, password: str) -> dict[str, str]:
    token = base64.b64encode(f"{username}:{password}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


def test_service_account_settings_are_hidden_on_debug_error_page() -> None:
    shown = {
        name: value
        for name, value in SafeExceptionReporterFilter().get_safe_settings().items()
        if name.startswith("GOOGLE_SERVICE_ACCOUNT")
    }

    assert shown
    assert set(shown.values()) == {SafeExceptionReporterFilter.cleansed_substitute}


@pytest.mark.django_db
def test_public_api_answers_the_same_whether_basic_password_is_right_or_wrong(
    client: Client, django_user_model: type[User], make_course: Callable[..., Course]
) -> None:
    password = secrets.token_urlsafe()
    django_user_model.objects.create_user("staff", password=password, is_staff=True)
    make_course("파이썬 입문")

    right = client.get(COURSE_LIST_URL, headers=basic_credentials("staff", password))
    wrong = client.get(COURSE_LIST_URL, headers=basic_credentials("staff", f"{password}-wrong"))

    assert right.status_code == wrong.status_code == 200
    assert right.json() == wrong.json()
