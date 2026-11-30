from typing import TYPE_CHECKING

import pytest
from django.urls import reverse

from courses.models import Course

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.test import Client
    from pytest_django import DjangoAssertNumQueries

LIST_URL = reverse("courses:api-list")
PAGE_SIZE = 20


@pytest.mark.django_db
def test_list_returns_only_active_courses_in_creation_order(
    client: Client, make_course: Callable[..., Course]
) -> None:
    make_course("파이썬 기초")
    make_course("숨긴 교육", is_active=False)
    make_course("Django 입문")

    response = client.get(LIST_URL)

    assert response.status_code == 200
    titles = [course["title"] for course in response.json()["results"]]
    assert titles == ["파이썬 기초", "Django 입문"]


@pytest.mark.django_db
def test_list_item_identifies_course_by_slug_with_absolute_image_url(client: Client) -> None:
    Course.objects.create(
        title="파이썬 기초", summary="요약", description="설명", image="courses/cover.png"
    )

    response = client.get(LIST_URL)

    assert response.json() == {
        "count": 1,
        "next": None,
        "previous": None,
        "results": [
            {
                "slug": "파이썬-기초",
                "title": "파이썬 기초",
                "summary": "요약",
                "image": "http://testserver/media/courses/cover.png",
            }
        ],
    }


@pytest.mark.django_db
def test_list_query_count_does_not_grow_with_courses(
    client: Client,
    make_course: Callable[..., Course],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    for title in ("파이썬 기초", "Django 입문", "쿠버네티스 운영"):
        make_course(title, curriculum=("1강", "2강"))

    with django_assert_num_queries(1):
        response = client.get(LIST_URL)

    assert response.json()["count"] == 3


@pytest.mark.django_db
def test_repeated_list_and_detail_requests_skip_database(
    client: Client,
    cached_course: Course,
    course_detail_url: Callable[[str], str],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    with django_assert_num_queries(0):
        listed = client.get(LIST_URL).json()
        detail = client.get(course_detail_url(cached_course.slug)).json()

    assert [course["title"] for course in listed["results"]] == [cached_course.title]
    assert detail["curriculum"] == [{"title": "변수", "description": ""}]


@pytest.mark.django_db
def test_courses_beyond_page_size_continue_on_next_page(
    client: Client, make_course: Callable[..., Course]
) -> None:
    for number in range(1, PAGE_SIZE + 2):
        make_course(f"교육 {number}")

    first = client.get(LIST_URL).json()
    second = client.get(first["next"]).json()

    assert (first["count"], len(first["results"])) == (PAGE_SIZE + 1, PAGE_SIZE)
    assert first["next"] == "http://testserver/api/courses/?page=2"
    assert [course["title"] for course in second["results"]] == [f"교육 {PAGE_SIZE + 1}"]
    assert (second["next"], second["previous"]) == (None, "http://testserver/api/courses/")


@pytest.mark.django_db
def test_page_out_of_range_is_not_found(client: Client, make_course: Callable[..., Course]) -> None:
    make_course("파이썬 기초")

    response = client.get(LIST_URL, {"page": 2})

    assert response.status_code == 404


@pytest.mark.django_db
def test_detail_returns_course_with_curriculum_in_order(
    client: Client,
    make_course: Callable[..., Course],
    course_detail_url: Callable[[str], str],
) -> None:
    course = make_course("파이썬 기초")
    course.curriculum_items.create(order=2, title="함수")
    course.curriculum_items.create(order=1, title="변수", description="값에 이름 붙이기")

    response = client.get(course_detail_url(course.slug))

    assert response.status_code == 200
    assert response.json() == {
        "slug": "파이썬-기초",
        "title": "파이썬 기초",
        "summary": "파이썬 기초 요약",
        "description": "파이썬 기초 설명",
        "image": None,
        "curriculum": [
            {"title": "변수", "description": "값에 이름 붙이기"},
            {"title": "함수", "description": ""},
        ],
    }


@pytest.mark.django_db
def test_detail_query_count_does_not_grow_with_curriculum(
    client: Client,
    make_course: Callable[..., Course],
    course_detail_url: Callable[[str], str],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    course = make_course("파이썬 기초", curriculum=("1강", "2강", "3강", "4강"))

    with django_assert_num_queries(2):
        response = client.get(course_detail_url(course.slug))

    assert len(response.json()["curriculum"]) == 4


@pytest.mark.django_db
def test_detail_of_inactive_course_is_not_found(
    client: Client,
    make_course: Callable[..., Course],
    course_detail_url: Callable[[str], str],
) -> None:
    course = make_course("숨긴 교육", is_active=False)

    response = client.get(course_detail_url(course.slug))

    assert response.status_code == 404


@pytest.mark.django_db
def test_detail_of_unknown_slug_is_not_found(
    client: Client, course_detail_url: Callable[[str], str]
) -> None:
    response = client.get(course_detail_url("없는-교육"))

    assert response.status_code == 404
