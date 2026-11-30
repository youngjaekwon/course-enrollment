from io import BytesIO
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from courses.models import Course

if TYPE_CHECKING:
    from django.test import Client
    from pytest_django.fixtures import Settings

ADD_URL = reverse("admin:courses_course_add")
CHANGELIST_URL = reverse("admin:courses_course_changelist")

type FormData = dict[str, str | SimpleUploadedFile]


def course_form(title: str, curriculum: list[tuple[int, str]] | None = None) -> FormData:
    items = curriculum or []
    data: FormData = {
        "title": title,
        "summary": "한 줄 소개",
        "description": "자세한 설명",
        "is_active": "on",
        "curriculum_items-TOTAL_FORMS": str(len(items)),
        "curriculum_items-INITIAL_FORMS": "0",
        "curriculum_items-MIN_NUM_FORMS": "0",
        "curriculum_items-MAX_NUM_FORMS": "1000",
    }
    for index, (order, item_title) in enumerate(items):
        data[f"curriculum_items-{index}-order"] = str(order)
        data[f"curriculum_items-{index}-title"] = item_title
    return data


def png_upload() -> SimpleUploadedFile:
    buffer = BytesIO()
    Image.new("RGB", (1, 1)).save(buffer, format="PNG")
    return SimpleUploadedFile("cover.png", buffer.getvalue(), content_type="image/png")


def create_course(client: Client, data: FormData) -> Course:
    response = client.post(ADD_URL, data)
    assert response.status_code == 302
    return Course.objects.latest("id")


@pytest.mark.django_db
def test_course_created_in_admin_gets_korean_slug_and_ordered_curriculum(
    admin_client: Client,
) -> None:
    form = course_form("Django로 시작하는 웹 개발", [(2, "모델"), (1, "환경 구성")])

    course = create_course(admin_client, form)

    assert course.slug == "django로-시작하는-웹-개발"
    assert [item.title for item in course.curriculum_items.all()] == ["환경 구성", "모델"]


@pytest.mark.django_db
def test_courses_with_same_title_get_numbered_slugs(admin_client: Client) -> None:
    first = create_course(admin_client, course_form("파이썬 입문"))
    second = create_course(admin_client, course_form("파이썬 입문"))

    assert (first.slug, second.slug) == ("파이썬-입문", "파이썬-입문-2")


@pytest.mark.django_db
def test_numbered_slug_stays_within_max_length(admin_client: Client) -> None:
    long_title = "가" * 100
    create_course(admin_client, course_form(long_title))

    second = create_course(admin_client, course_form(long_title))

    assert second.slug == "가" * 98 + "-2"


@pytest.mark.django_db
def test_editing_title_keeps_existing_slug(admin_client: Client) -> None:
    course = create_course(admin_client, course_form("파이썬 입문"))
    change_url = reverse("admin:courses_course_change", args=[course.pk])

    response = admin_client.post(change_url, course_form("파이썬 중급"))

    assert response.status_code == 302
    course.refresh_from_db()
    assert (course.title, course.slug) == ("파이썬 중급", "파이썬-입문")


@pytest.mark.django_db
def test_title_without_letters_or_digits_is_rejected(admin_client: Client) -> None:
    response = admin_client.post(ADD_URL, course_form("!!!"))

    assert response.status_code == 200
    assert "제목에 글자나 숫자가 하나 이상 있어야 합니다." in response.content.decode()
    assert not Course.objects.exists()


@pytest.mark.django_db
def test_uploaded_image_is_stored_under_media_root(
    admin_client: Client, settings: Settings, tmp_path: Path
) -> None:
    settings.MEDIA_ROOT = tmp_path
    form = course_form("이미지가 있는 교육")
    form["image"] = png_upload()

    course = create_course(admin_client, form)

    stored = Path(course.image.path)
    assert stored.is_file()
    assert stored.parent == tmp_path / "courses"


@pytest.mark.django_db
def test_admin_search_finds_course_by_title(admin_client: Client) -> None:
    Course.objects.create(title="파이썬 입문", summary="소개", description="설명")
    Course.objects.create(title="자바 입문", summary="소개", description="설명")

    response = admin_client.get(CHANGELIST_URL, {"q": "파이썬"})

    content = response.content.decode()
    assert "파이썬 입문" in content
    assert "자바 입문" not in content
