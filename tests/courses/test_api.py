import datetime as dt
from typing import TYPE_CHECKING

import pytest
from django.urls import reverse

from courses.models import CourseLevel, DeliveryMode

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.test import Client
    from pytest_django import DjangoAssertNumQueries

    from courses.models import Course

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
def test_list_item_shows_classification_schedule_and_curriculum_count(
    client: Client, make_course: Callable[..., Course]
) -> None:
    make_course(
        "파이썬 기초",
        category="웹 개발",
        level=CourseLevel.BEGINNER,
        delivery_mode=DeliveryMode.BLENDED,
        image="courses/cover.png",
        recruitment_deadline=dt.date(2099, 12, 4),
        start_date=dt.date(2100, 1, 5),
        end_date=dt.date(2100, 1, 29),
        curriculum=("변수", "함수"),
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
                "summary": "파이썬 기초 요약",
                "image": "http://testserver/media/courses/cover.png",
                "category": {"slug": "웹-개발", "name": "웹 개발"},
                "level": "BEGINNER",
                "level_label": "초급",
                "delivery_mode": "BLENDED",
                "delivery_mode_label": "온오프라인",
                "start_date": "2100-01-05",
                "end_date": "2100-01-29",
                "recruitment_deadline": "2099-12-04",
                "curriculum_count": 2,
            }
        ],
    }


@pytest.mark.django_db
def test_course_without_classification_is_still_listed(
    client: Client, make_course: Callable[..., Course]
) -> None:
    make_course("분류 전 교육", category=None, level="", delivery_mode="")

    item = client.get(LIST_URL).json()["results"][0]

    assert (item["category"], item["level"], item["level_label"]) == (None, "", "")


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
        "category": {"slug": "프로그래밍", "name": "프로그래밍"},
        "level": "INTRODUCTORY",
        "level_label": "입문",
        "delivery_mode": "ONLINE",
        "delivery_mode_label": "온라인",
        "start_date": course.start_date.isoformat(),
        "end_date": course.end_date.isoformat(),
        "recruitment_deadline": course.recruitment_deadline.isoformat(),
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
