import datetime as dt
from typing import TYPE_CHECKING

import pytest
from django.urls import reverse
from django.utils import timezone

from config.frontend import korean_date
from courses.models import CourseLevel

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.test import Client

    from courses.models import Course

pytestmark = pytest.mark.django_db


def detail_page(client: Client, course: Course) -> str:
    response = client.get(reverse("courses:detail", kwargs={"slug": course.slug}))
    assert response.status_code == 200
    return response.content.decode()


def test_detail_page_shows_course_information(
    client: Client, make_course: Callable[..., Course]
) -> None:
    today = timezone.localdate()
    start = today + dt.timedelta(days=10)
    course = make_course(
        "파이썬 기초",
        summary="코딩이 처음인 분을 위한 교육입니다.",
        level=CourseLevel.BEGINNER,
        curriculum=("개발 환경 준비", "변수와 자료형"),
        recruitment_deadline=today + dt.timedelta(days=3),
        start_date=start,
        end_date=start + dt.timedelta(days=24),
    )

    page = detail_page(client, course)

    assert "<title>파이썬 기초 | 아카데미</title>" in page
    assert '<meta name="description" content="코딩이 처음인 분을 위한 교육입니다.">' in page
    assert '<span class="tag">프로그래밍</span><span class="tag">온라인</span>' in page
    assert '<span class="tag tag--urgent">마감 임박</span>' in page
    assert "<dt>난이도</dt><dd>초급</dd>" in page
    assert f"<dd>4주, {korean_date(start)} ~ " in page
    assert '<strong class="course-detail__d-day">D-3</strong>' in page
    assert "<dt>구성</dt><dd>2개 과정</dd>" in page
    assert '<span class="course-detail__lesson-number">02</span>변수와 자료형' in page


def test_course_shorter_than_a_week_shows_duration_in_days(
    client: Client, make_course: Callable[..., Course]
) -> None:
    today = timezone.localdate()
    start = today + dt.timedelta(days=10)
    course = make_course(
        "파이썬 특강",
        recruitment_deadline=today,
        start_date=start,
        end_date=start + dt.timedelta(days=2),
    )

    page = detail_page(client, course)

    assert f"<dd>3일, {korean_date(start)} ~ " in page


def test_detail_page_links_to_category_and_apply_page(
    client: Client, make_course: Callable[..., Course]
) -> None:
    course = make_course("파이썬 기초")
    course_url = reverse("courses:detail", kwargs={"slug": course.slug})

    page = detail_page(client, course)

    assert (
        '<a href="/?category=%ED%94%84%EB%A1%9C%EA%B7%B8%EB%9E%98%EB%B0%8D">프로그래밍</a>' in page
    )
    assert f'<a class="button button--primary" href="{course_url}apply/">신청하기</a>' in page
    assert f'<meta property="og:url" content="http://testserver{course_url}">' in page


def test_detail_page_without_classification_shows_it_as_undecided(
    client: Client, make_course: Callable[..., Course]
) -> None:
    course = make_course("파이썬 기초", category=None, level="", delivery_mode="")

    page = detail_page(client, course)

    assert "<dt>분야</dt><dd>미정</dd>" in page
    assert "<dt>난이도</dt><dd>미정</dd>" in page
    assert 'class="tag"' not in page


def test_closed_course_cannot_be_applied_for(
    client: Client, make_course: Callable[..., Course]
) -> None:
    yesterday = timezone.localdate() - dt.timedelta(days=1)
    course = make_course("파이썬 기초", recruitment_deadline=yesterday)

    page = detail_page(client, course)

    assert "신청하기" not in page
    assert '<span class="button button--primary" aria-disabled="true">모집 마감</span>' in page
    assert "모집이 마감된 교육입니다." in page


def test_detail_page_shows_related_courses_in_same_category(
    client: Client, make_course: Callable[..., Course]
) -> None:
    course = make_course("파이썬 기초")
    make_course("Django 입문")
    make_course("데이터 분석", category="데이터")

    page = detail_page(client, course)

    assert '<span class="course-detail__related-title">Django 입문</span>' in page
    assert "데이터 분석" not in page


def test_detail_page_hides_related_section_without_related_courses(
    client: Client, make_course: Callable[..., Course]
) -> None:
    course = make_course("파이썬 기초")

    page = detail_page(client, course)

    assert 'id="related"' not in page
    assert 'href="#related"' not in page


def test_inactive_course_page_is_not_found(
    client: Client, make_course: Callable[..., Course]
) -> None:
    course = make_course("파이썬 기초", is_active=False)

    response = client.get(reverse("courses:detail", kwargs={"slug": course.slug}))

    assert response.status_code == 404


def test_unknown_course_page_is_not_found(client: Client) -> None:
    response = client.get(reverse("courses:detail", kwargs={"slug": "없는-교육"}))

    assert response.status_code == 404
