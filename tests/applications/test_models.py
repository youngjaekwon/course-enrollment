from typing import TYPE_CHECKING

import pytest
from django.db import IntegrityError

from applications.models import Application
from courses.models import Course

if TYPE_CHECKING:
    from collections.abc import Callable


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
