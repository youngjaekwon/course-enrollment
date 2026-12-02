import datetime as dt
from io import BytesIO
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from courses.models import Course, CourseLevel, DeliveryMode

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.test import Client
    from pytest_django import DjangoCaptureOnCommitCallbacks
    from pytest_django.fixtures import Settings

    from courses.models import Category

ADD_URL = reverse("admin:courses_course_add")
CHANGELIST_URL = reverse("admin:courses_course_changelist")

type FormData = dict[str, str | SimpleUploadedFile]
type CourseForm = Callable[..., FormData]


def png_upload() -> SimpleUploadedFile:
    buffer = BytesIO()
    Image.new("RGB", (1, 1)).save(buffer, format="PNG")
    return SimpleUploadedFile("cover.png", buffer.getvalue(), content_type="image/png")


def create_course_in_admin(client: Client, data: FormData) -> Course:
    response = client.post(ADD_URL, data)
    assert response.status_code == 302
    return Course.objects.latest("id")


def change_url(course: Course) -> str:
    return reverse("admin:courses_course_change", args=[course.pk])


@pytest.fixture
def course_form(make_category: Callable[[str], Category]) -> CourseForm:
    def form(title: str, curriculum: list[tuple[int, str]] | None = None) -> FormData:
        items = curriculum or []
        today = timezone.localdate()
        data: FormData = {
            "title": title,
            "summary": "한 줄 소개",
            "description": "자세한 설명",
            "is_active": "on",
            "category": str(make_category("프로그래밍").pk),
            "level": CourseLevel.INTRODUCTORY,
            "delivery_mode": DeliveryMode.ONLINE,
            "recruitment_deadline": str(today + dt.timedelta(days=7)),
            "start_date": str(today + dt.timedelta(days=14)),
            "end_date": str(today + dt.timedelta(days=42)),
            "curriculum_items-TOTAL_FORMS": str(len(items)),
            "curriculum_items-INITIAL_FORMS": "0",
            "curriculum_items-MIN_NUM_FORMS": "0",
            "curriculum_items-MAX_NUM_FORMS": "1000",
        }
        for index, (order, item_title) in enumerate(items):
            data[f"curriculum_items-{index}-order"] = str(order)
            data[f"curriculum_items-{index}-title"] = item_title
        return data

    return form


@pytest.mark.django_db
def test_course_created_in_admin_gets_korean_slug_and_ordered_curriculum(
    admin_client: Client, course_form: CourseForm
) -> None:
    form = course_form("Django로 시작하는 웹 개발", [(2, "모델"), (1, "환경 구성")])

    course = create_course_in_admin(admin_client, form)

    assert course.slug == "django로-시작하는-웹-개발"
    assert [item.title for item in course.curriculum_items.all()] == ["환경 구성", "모델"]


@pytest.mark.django_db
def test_slug_entered_in_admin_is_kept(admin_client: Client, course_form: CourseForm) -> None:
    form = {**course_form("Django로 시작하는 웹 개발"), "slug": "django-web"}

    course = create_course_in_admin(admin_client, form)

    assert course.slug == "django-web"


@pytest.mark.django_db
@pytest.mark.parametrize("slug", ["Django-web", "django--web", "django-web-", "장고 웹"])
def test_slug_unlike_one_made_from_title_is_rejected(
    admin_client: Client, course_form: CourseForm, slug: str
) -> None:
    response = admin_client.post(ADD_URL, {**course_form("파이썬 입문"), "slug": slug})

    assert set(response.context["adminform"].form.errors) == {"slug"}
    assert not Course.objects.exists()


@pytest.mark.django_db
def test_slug_already_taken_is_rejected(
    admin_client: Client, course_form: CourseForm, make_course: Callable[..., Course]
) -> None:
    make_course("파이썬 입문")

    response = admin_client.post(ADD_URL, {**course_form("파이썬 중급"), "slug": "파이썬-입문"})

    assert set(response.context["adminform"].form.errors) == {"slug"}
    assert Course.objects.count() == 1


@pytest.mark.django_db
def test_slug_cannot_be_changed_in_admin(admin_client: Client, course_form: CourseForm) -> None:
    course = create_course_in_admin(admin_client, course_form("파이썬 입문"))

    response = admin_client.post(
        change_url(course), {**course_form("파이썬 중급"), "slug": "바꾼-slug"}
    )

    assert response.status_code == 302
    course.refresh_from_db()
    assert (course.title, course.slug) == ("파이썬 중급", "파이썬-입문")


@pytest.mark.django_db
def test_title_without_letters_or_digits_is_rejected(
    admin_client: Client, course_form: CourseForm
) -> None:
    response = admin_client.post(ADD_URL, course_form("!!!"))

    assert response.status_code == 200
    assert "제목에 글자나 숫자가 하나 이상 있어야 합니다." in response.content.decode()
    assert not Course.objects.exists()


@pytest.mark.django_db
def test_classification_is_required_in_admin(admin_client: Client, course_form: CourseForm) -> None:
    form = {**course_form("파이썬 입문"), "category": "", "level": "", "delivery_mode": ""}

    response = admin_client.post(ADD_URL, form)

    assert set(response.context["adminform"].form.errors) == {
        "category",
        "level",
        "delivery_mode",
    }
    assert not Course.objects.exists()


@pytest.mark.django_db
def test_schedule_out_of_order_is_rejected(admin_client: Client, course_form: CourseForm) -> None:
    form = {
        **course_form("파이썬 입문"),
        "recruitment_deadline": "2099-12-10",
        "start_date": "2099-12-05",
        "end_date": "2099-12-01",
    }

    response = admin_client.post(ADD_URL, form)

    content = response.content.decode()
    assert "시작일은 종료일보다 늦을 수 없습니다." in content
    assert "모집 마감일은 시작일보다 늦을 수 없습니다." in content
    assert not Course.objects.exists()


@pytest.mark.django_db
def test_uploaded_image_is_stored_under_media_root(
    admin_client: Client, course_form: CourseForm, settings: Settings, tmp_path: Path
) -> None:
    settings.MEDIA_ROOT = tmp_path
    form = course_form("이미지가 있는 교육")
    form["image"] = png_upload()

    course = create_course_in_admin(admin_client, form)

    stored = Path(course.image.path)
    assert stored.is_file()
    assert stored.parent == tmp_path / "courses"


@pytest.mark.django_db
def test_replacing_image_in_admin_deletes_previous_files(
    admin_client: Client,
    course_form: CourseForm,
    course_with_image: Course,
    stored_image_paths: Callable[[Course], list[Path]],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    previous_images = stored_image_paths(course_with_image)
    form = course_form("파이썬 기초")
    form["image"] = png_upload()

    with django_capture_on_commit_callbacks(execute=True):
        admin_client.post(change_url(course_with_image), form)

    course_with_image.refresh_from_db()
    assert all(path.is_file() for path in stored_image_paths(course_with_image))
    assert not any(path.exists() for path in previous_images)


@pytest.mark.django_db
def test_clearing_image_in_admin_deletes_files(
    admin_client: Client,
    course_form: CourseForm,
    course_with_image: Course,
    stored_image_paths: Callable[[Course], list[Path]],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    previous_images = stored_image_paths(course_with_image)

    with django_capture_on_commit_callbacks(execute=True):
        admin_client.post(
            change_url(course_with_image), {**course_form("파이썬 기초"), "image-clear": "on"}
        )

    course_with_image.refresh_from_db()
    assert not course_with_image.image
    assert course_with_image.image_variants == []
    assert not any(path.exists() for path in previous_images)


@pytest.mark.django_db
def test_admin_search_finds_course_by_title(
    admin_client: Client, make_course: Callable[..., Course]
) -> None:
    make_course("파이썬 입문")
    make_course("자바 입문")

    response = admin_client.get(CHANGELIST_URL, {"q": "파이썬"})

    content = response.content.decode()
    assert "파이썬 입문" in content
    assert "자바 입문" not in content


@pytest.mark.django_db
def test_admin_change_form_refreshes_cached_api(
    admin_client: Client,
    course_form: CourseForm,
    cached_course: Course,
    course_detail_url: Callable[[str], str],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    with django_capture_on_commit_callbacks(execute=True):
        admin_client.post(change_url(cached_course), course_form("파이썬 중급", [(2, "함수")]))

    listed = admin_client.get(reverse("courses:api-list")).json()["results"]
    detail = admin_client.get(course_detail_url(cached_course.slug)).json()
    assert [course["title"] for course in listed] == ["파이썬 중급"]
    assert detail["title"] == "파이썬 중급"
    assert [item["title"] for item in detail["curriculum"]] == ["변수", "함수"]


@pytest.mark.django_db
def test_admin_delete_view_refreshes_cached_api(
    admin_client: Client,
    cached_course: Course,
    course_detail_url: Callable[[str], str],
    listed_course_titles: Callable[[], list[str]],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    delete_url = reverse("admin:courses_course_delete", args=[cached_course.pk])
    detail_url = course_detail_url(cached_course.slug)

    with django_capture_on_commit_callbacks(execute=True):
        admin_client.post(delete_url, {"post": "yes"})

    assert listed_course_titles() == []
    assert admin_client.get(detail_url).status_code == 404


@pytest.mark.django_db
def test_admin_bulk_delete_action_refreshes_cached_api(
    admin_client: Client,
    cached_course: Course,
    course_detail_url: Callable[[str], str],
    listed_course_titles: Callable[[], list[str]],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    detail_url = course_detail_url(cached_course.slug)
    action = {
        "action": "delete_selected",
        "_selected_action": [str(cached_course.pk)],
        "post": "yes",
    }

    with django_capture_on_commit_callbacks(execute=True):
        admin_client.post(CHANGELIST_URL, action)

    assert listed_course_titles() == []
    assert admin_client.get(detail_url).status_code == 404
