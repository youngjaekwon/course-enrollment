import datetime as dt
from typing import TYPE_CHECKING

import pytest
from django.db import IntegrityError
from django.utils import timezone

from applications.models import Application
from courses.models import Course

if TYPE_CHECKING:
    from collections.abc import Callable


@pytest.fixture
def make_application() -> Callable[..., Application]:
    def make(course: Course, email: str, **fields: object) -> Application:
        return Application.objects.create(
            course=course,
            email=email,
            name="홍길동",
            postal_code="06236",
            address="서울특별시 강남구 테헤란로 152",
            contact_date=dt.date(2026, 12, 15),
            agreed_at=timezone.now(),
            **fields,
        )

    return make


@pytest.fixture
def course() -> Course:
    return Course.objects.create(title="파이썬 입문", summary="요약", description="설명")


@pytest.mark.django_db
def test_same_email_can_apply_to_different_courses(
    course: Course, make_application: Callable[..., Application]
) -> None:
    other_course = Course.objects.create(title="파이썬 중급", summary="요약", description="설명")

    make_application(course, "hong@example.com")
    make_application(other_course, "hong@example.com")

    assert Application.objects.filter(email="hong@example.com").count() == 2


@pytest.mark.django_db
def test_same_email_cannot_apply_twice_to_same_course(
    course: Course, make_application: Callable[..., Application]
) -> None:
    make_application(course, "hong@example.com")

    with pytest.raises(IntegrityError):
        make_application(course, "hong@example.com")


@pytest.mark.django_db
def test_unknown_status_is_rejected(
    course: Course, make_application: Callable[..., Application]
) -> None:
    with pytest.raises(IntegrityError):
        make_application(course, "hong@example.com", status="UNKNOWN")
