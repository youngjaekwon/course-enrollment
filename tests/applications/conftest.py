import datetime as dt
from typing import TYPE_CHECKING

import pytest
from django.utils import timezone

from applications.models import Application
from courses.models import Course

if TYPE_CHECKING:
    from collections.abc import Callable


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
