from typing import TYPE_CHECKING

import pytest
from django.core.files.base import ContentFile
from django.urls import reverse

from courses.models import Course

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from django.test import Client
    from pytest_django.fixtures import Settings


@pytest.fixture
def make_course() -> Callable[..., Course]:
    def make(title: str, *, is_active: bool = True, curriculum: tuple[str, ...] = ()) -> Course:
        course = Course.objects.create(
            title=title, summary=f"{title} 요약", description=f"{title} 설명", is_active=is_active
        )
        for order, item_title in enumerate(curriculum, start=1):
            course.curriculum_items.create(order=order, title=item_title)
        return course

    return make


@pytest.fixture
def course_detail_url() -> Callable[[str], str]:
    def detail_url(slug: str) -> str:
        return reverse("courses:api-detail", kwargs={"slug": slug})

    return detail_url


@pytest.fixture
def listed_course_titles(client: Client) -> Callable[[], list[str]]:
    def titles() -> list[str]:
        response = client.get(reverse("courses:api-list"))
        return [course["title"] for course in response.json()["results"]]

    return titles


@pytest.fixture
def cached_course(
    client: Client,
    make_course: Callable[..., Course],
    course_detail_url: Callable[[str], str],
) -> Course:
    course = make_course("파이썬 기초", curriculum=("변수",))
    client.get(reverse("courses:api-list"))
    client.get(course_detail_url(course.slug))
    return course


@pytest.fixture
def course_with_image(
    make_course: Callable[..., Course], settings: Settings, tmp_path: Path
) -> Course:
    settings.MEDIA_ROOT = tmp_path
    course = make_course("파이썬 기초")
    course.image.save("cover.png", ContentFile(b"cover"))
    return course
