from io import BytesIO
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
from django.core.files.base import ContentFile
from django.urls import reverse
from PIL import Image

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.test import Client
    from pytest_django.fixtures import Settings

    from courses.models import Course


@pytest.fixture
def course_detail_url() -> Callable[[str], str]:
    def detail_url(slug: str) -> str:
        return reverse("courses:api-detail", kwargs={"slug": slug})

    return detail_url


@pytest.fixture
def listed_course_titles(client: Client) -> Callable[..., list[str]]:
    def titles(params: dict[str, Any] | None = None) -> list[str]:
        response = client.get(reverse("courses:api-list"), params)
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
def image_file() -> Callable[..., ContentFile[bytes]]:
    def make(
        size: tuple[int, int], image_format: str = "JPEG", mode: str = "RGB", **options: object
    ) -> ContentFile[bytes]:
        buffer = BytesIO()
        Image.new(mode, size).save(buffer, image_format, **options)
        return ContentFile(buffer.getvalue())

    return make


@pytest.fixture
def stored_image_paths() -> Callable[[Course], list[Path]]:
    def paths(course: Course) -> list[Path]:
        names = [course.image.name, *(name for _, name in course.image_variants)]
        return [Path(course.image.storage.path(name)) for name in names]

    return paths


@pytest.fixture
def course_with_image(
    make_course: Callable[..., Course],
    image_file: Callable[..., ContentFile[bytes]],
    settings: Settings,
    tmp_path: Path,
) -> Course:
    settings.MEDIA_ROOT = tmp_path
    course = make_course("파이썬 기초")
    course.image.save("cover.png", image_file((1600, 900), "PNG"))
    return course
