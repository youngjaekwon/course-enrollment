from typing import TYPE_CHECKING

import pytest
from django.core.cache import cache
from django.db import transaction
from django.urls import reverse
from redis.exceptions import ConnectionError as RedisConnectionError

from courses.models import Course

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from django.test import Client
    from pytest_django import DjangoCaptureOnCommitCallbacks

    from courses.models import Category


def curriculum_titles(client: Client, detail_url: str) -> list[str]:
    return [item["title"] for item in client.get(detail_url).json()["curriculum"]]


@pytest.mark.django_db
def test_new_course_appears_in_list(
    cached_course: Course,
    make_course: Callable[..., Course],
    listed_course_titles: Callable[[], list[str]],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    with django_capture_on_commit_callbacks(execute=True):
        make_course("Django 입문")

    assert listed_course_titles() == [cached_course.title, "Django 입문"]


@pytest.mark.django_db
def test_edited_course_is_shown_in_list_and_detail(
    client: Client,
    cached_course: Course,
    course_detail_url: Callable[[str], str],
    listed_course_titles: Callable[[], list[str]],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    with django_capture_on_commit_callbacks(execute=True):
        cached_course.title = "파이썬 중급"
        cached_course.save()

    assert listed_course_titles() == ["파이썬 중급"]
    assert client.get(course_detail_url(cached_course.slug)).json()["title"] == "파이썬 중급"


@pytest.mark.django_db
def test_changed_classification_is_shown_in_list_and_detail(
    client: Client,
    cached_course: Course,
    make_category: Callable[[str], Category],
    course_detail_url: Callable[[str], str],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    with django_capture_on_commit_callbacks(execute=True):
        cached_course.category = make_category("데이터")
        cached_course.save()

    listed = client.get(reverse("courses:api-list")).json()["results"]
    detail = client.get(course_detail_url(cached_course.slug)).json()
    assert listed[0]["category"]["name"] == detail["category"]["name"] == "데이터"


@pytest.mark.django_db
def test_renamed_category_is_shown_in_list_and_detail(
    client: Client,
    cached_course: Course,
    course_detail_url: Callable[[str], str],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    category = cached_course.category
    assert category is not None

    with django_capture_on_commit_callbacks(execute=True):
        category.name = "개발"
        category.save()

    listed = client.get(reverse("courses:api-list")).json()["results"]
    detail = client.get(course_detail_url(cached_course.slug)).json()
    assert listed[0]["category"]["name"] == detail["category"]["name"] == "개발"


@pytest.mark.django_db
def test_deactivated_course_disappears(
    client: Client,
    cached_course: Course,
    course_detail_url: Callable[[str], str],
    listed_course_titles: Callable[[], list[str]],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    with django_capture_on_commit_callbacks(execute=True):
        cached_course.is_active = False
        cached_course.save()

    assert listed_course_titles() == []
    assert client.get(course_detail_url(cached_course.slug)).status_code == 404


@pytest.mark.django_db
def test_deleted_course_disappears(
    client: Client,
    cached_course: Course,
    course_detail_url: Callable[[str], str],
    listed_course_titles: Callable[[], list[str]],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    detail_url = course_detail_url(cached_course.slug)

    with django_capture_on_commit_callbacks(execute=True):
        cached_course.delete()

    assert listed_course_titles() == []
    assert client.get(detail_url).status_code == 404


@pytest.mark.django_db
def test_curriculum_changes_are_shown_in_detail(
    client: Client,
    cached_course: Course,
    course_detail_url: Callable[[str], str],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    detail_url = course_detail_url(cached_course.slug)

    with django_capture_on_commit_callbacks(execute=True):
        cached_course.curriculum_items.create(order=2, title="함수")
    assert curriculum_titles(client, detail_url) == ["변수", "함수"]

    with django_capture_on_commit_callbacks(execute=True):
        cached_course.curriculum_items.get(title="변수").delete()
    assert curriculum_titles(client, detail_url) == ["함수"]


@pytest.mark.django_db
def test_cache_is_kept_until_the_change_is_committed(
    cached_course: Course,
    listed_course_titles: Callable[[], list[str]],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    with django_capture_on_commit_callbacks() as callbacks:
        cached_course.title = "파이썬 중급"
        cached_course.save()

    assert listed_course_titles() == ["파이썬 기초"]

    for callback in callbacks:
        callback()

    assert listed_course_titles() == ["파이썬 중급"]


@pytest.mark.django_db
def test_failed_cache_deletion_does_not_fail_the_save(
    cached_course: Course,
    listed_course_titles: Callable[[], list[str]],
    monkeypatch: pytest.MonkeyPatch,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    def unreachable_cache(*_: object) -> None:
        raise RedisConnectionError

    monkeypatch.setattr(cache, "delete_many", unreachable_cache)

    with django_capture_on_commit_callbacks(execute=True):
        cached_course.title = "파이썬 중급"
        cached_course.save()

    cached_course.refresh_from_db()
    assert cached_course.title == "파이썬 중급"
    assert listed_course_titles() == ["파이썬 기초"]


@pytest.mark.django_db
def test_deleting_course_deletes_its_image_and_variants(
    course_with_image: Course,
    stored_image_paths: Callable[[Course], list[Path]],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    images = stored_image_paths(course_with_image)

    with django_capture_on_commit_callbacks(execute=True):
        course_with_image.delete()

    assert len(images) == 4
    assert not any(path.exists() for path in images)


@pytest.mark.django_db
def test_course_is_deleted_even_when_its_image_files_cannot_be_removed(
    course_with_image: Course,
    monkeypatch: pytest.MonkeyPatch,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    def unreachable_storage(*_: object) -> None:
        raise OSError

    monkeypatch.setattr(course_with_image.image.storage, "delete", unreachable_storage)

    with django_capture_on_commit_callbacks(execute=True):
        course_with_image.delete()

    assert not Course.objects.exists()


@pytest.mark.django_db
def test_image_files_are_kept_when_course_deletion_is_rolled_back(
    course_with_image: Course,
    stored_image_paths: Callable[[Course], list[Path]],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    images = stored_image_paths(course_with_image)

    with django_capture_on_commit_callbacks(execute=True), transaction.atomic():
        course_with_image.delete()
        transaction.set_rollback(True)

    assert all(path.is_file() for path in images)
