import datetime as dt
from typing import TYPE_CHECKING

import pytest
from django.core.cache import cache
from django.utils import timezone

from applications.models import Application
from courses.models import Course

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.contrib.auth.models import User
    from django.test import Client


@pytest.fixture(autouse=True)
def empty_cache() -> None:
    cache.clear()


@pytest.fixture
def course() -> Course:
    return Course.objects.create(title="파이썬 입문", summary="요약", description="설명")


@pytest.fixture
def make_application() -> Callable[..., Application]:
    def make(course: Course, email: str, **fields: object) -> Application:
        defaults: dict[str, object] = {
            "name": "홍길동",
            "postal_code": "06236",
            "address": "서울특별시 강남구 테헤란로 152",
            "contact_date": dt.date(2026, 12, 15),
            "agreed_at": timezone.now(),
        }
        return Application.objects.create(course=course, email=email, **(defaults | fields))

    return make


@pytest.fixture
def staff_user(django_user_model: type[User]) -> User:
    return django_user_model.objects.create_user("staff", is_staff=True)


@pytest.fixture
def staff_client(client: Client, staff_user: User) -> Client:
    client.force_login(staff_user)
    return client
