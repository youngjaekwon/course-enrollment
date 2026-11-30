from typing import TYPE_CHECKING

import pytest
from django.urls import reverse

from courses.models import Course

if TYPE_CHECKING:
    from django.test import Client
    from pytest_django import DjangoAssertNumQueries

LIST_URL = reverse("courses:api-list")
PAGE_SIZE = 20


def create_course(
    title: str, *, is_active: bool = True, curriculum: tuple[str, ...] = ()
) -> Course:
    course = Course.objects.create(
        title=title, summary=f"{title} 요약", description=f"{title} 설명", is_active=is_active
    )
    for order, item_title in enumerate(curriculum, start=1):
        course.curriculum_items.create(order=order, title=item_title)
    return course


def detail_url(slug: str) -> str:
    return reverse("courses:api-detail", kwargs={"slug": slug})


@pytest.mark.django_db
def test_list_returns_only_active_courses_in_creation_order(client: Client) -> None:
    create_course("파이썬 기초")
    create_course("숨긴 교육", is_active=False)
    create_course("Django 입문")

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
    client: Client, django_assert_num_queries: DjangoAssertNumQueries
) -> None:
    for title in ("파이썬 기초", "Django 입문", "쿠버네티스 운영"):
        create_course(title, curriculum=("1강", "2강"))

    with django_assert_num_queries(2):
        response = client.get(LIST_URL)

    assert response.json()["count"] == 3


@pytest.mark.django_db
def test_courses_beyond_page_size_continue_on_next_page(client: Client) -> None:
    for number in range(1, PAGE_SIZE + 2):
        create_course(f"교육 {number}")

    first = client.get(LIST_URL).json()
    second = client.get(first["next"]).json()

    assert (first["count"], len(first["results"])) == (PAGE_SIZE + 1, PAGE_SIZE)
    assert first["next"] == "http://testserver/api/courses/?page=2"
    assert [course["title"] for course in second["results"]] == [f"교육 {PAGE_SIZE + 1}"]
    assert (second["next"], second["previous"]) == (None, "http://testserver/api/courses/")


@pytest.mark.django_db
def test_page_out_of_range_is_not_found(client: Client) -> None:
    create_course("파이썬 기초")

    response = client.get(LIST_URL, {"page": 2})

    assert response.status_code == 404


@pytest.mark.django_db
def test_detail_returns_course_with_curriculum_in_order(client: Client) -> None:
    course = create_course("파이썬 기초")
    course.curriculum_items.create(order=2, title="함수")
    course.curriculum_items.create(order=1, title="변수", description="값에 이름 붙이기")

    response = client.get(detail_url(course.slug))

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
    client: Client, django_assert_num_queries: DjangoAssertNumQueries
) -> None:
    course = create_course("파이썬 기초", curriculum=("1강", "2강", "3강", "4강"))

    with django_assert_num_queries(2):
        response = client.get(detail_url(course.slug))

    assert len(response.json()["curriculum"]) == 4


@pytest.mark.django_db
def test_detail_of_inactive_course_is_not_found(client: Client) -> None:
    course = create_course("숨긴 교육", is_active=False)

    response = client.get(detail_url(course.slug))

    assert response.status_code == 404


@pytest.mark.django_db
def test_detail_of_unknown_slug_is_not_found(client: Client) -> None:
    response = client.get(detail_url("없는-교육"))

    assert response.status_code == 404
