from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from django.db import transaction

if TYPE_CHECKING:
    from collections.abc import Callable

    from pytest_django import DjangoCaptureOnCommitCallbacks

    from courses.models import Course


@pytest.mark.django_db
def test_slug_is_made_from_korean_title(make_course: Callable[..., Course]) -> None:
    course = make_course("Django로 시작하는 웹 개발")

    assert course.slug == "django로-시작하는-웹-개발"


@pytest.mark.django_db
def test_courses_with_same_title_get_numbered_slugs(make_course: Callable[..., Course]) -> None:
    slugs = [make_course("파이썬 입문").slug for _ in range(3)]

    assert slugs == ["파이썬-입문", "파이썬-입문-2", "파이썬-입문-3"]


@pytest.mark.django_db
def test_numbered_slug_stays_within_max_length(make_course: Callable[..., Course]) -> None:
    long_title = "가" * 100
    make_course(long_title)

    second = make_course(long_title)

    assert second.slug == "가" * 98 + "-2"


@pytest.mark.django_db
def test_editing_title_keeps_existing_slug(make_course: Callable[..., Course]) -> None:
    course = make_course("파이썬 입문")

    course.title = "파이썬 중급"
    course.save()

    course.refresh_from_db()
    assert course.slug == "파이썬-입문"


@pytest.mark.django_db
def test_curriculum_is_ordered_by_order(make_course: Callable[..., Course]) -> None:
    course = make_course("파이썬 입문")
    course.curriculum_items.create(order=2, title="함수")
    course.curriculum_items.create(order=1, title="변수")

    assert [item.title for item in course.curriculum_items.all()] == ["변수", "함수"]


@pytest.mark.django_db
def test_editing_other_fields_keeps_image_file(
    course_with_image: Course,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    with django_capture_on_commit_callbacks(execute=True):
        course_with_image.title = "파이썬 중급"
        course_with_image.save()

    assert Path(course_with_image.image.path).is_file()


@pytest.mark.django_db
def test_cleared_image_file_is_kept_when_save_is_rolled_back(
    course_with_image: Course,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    previous_image = Path(course_with_image.image.path)

    with django_capture_on_commit_callbacks(execute=True), transaction.atomic():
        course_with_image.image = ""
        course_with_image.save()
        transaction.set_rollback(True)

    assert previous_image.is_file()
