import datetime as dt
from typing import TYPE_CHECKING

import pytest
from django.urls import reverse
from django.utils import timezone

from courses.models import Course, CourseLevel, DeliveryMode

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.test import Client
    from pytest_django import DjangoAssertNumQueries

    from courses.models import Category

LIST_URL = reverse("courses:api-list")
FACETS_URL = reverse("courses:api-facets")
PAGE_SIZE = 20
LARGE_PAGE_SIZE = 40
SEARCH_MAX_LENGTH = 100
INTRODUCTORY = CourseLevel.INTRODUCTORY


def related_url(slug: str) -> str:
    return reverse("courses:api-related", kwargs={"slug": slug})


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
        recruitment_deadline=dt.date(2099, 12, 4),
        start_date=dt.date(2100, 1, 5),
        end_date=dt.date(2100, 1, 29),
        curriculum=("변수", "함수"),
    )

    response = client.get(LIST_URL)

    days_left = (dt.date(2099, 12, 4) - timezone.localdate()).days
    assert response.json() == {
        "count": 1,
        "next": None,
        "previous": None,
        "results": [
            {
                "slug": "파이썬-기초",
                "title": "파이썬 기초",
                "summary": "파이썬 기초 요약",
                "image": None,
                "image_srcset": "",
                "category": {"slug": "웹-개발", "name": "웹 개발"},
                "level": "BEGINNER",
                "level_label": "초급",
                "delivery_mode": "BLENDED",
                "delivery_mode_label": "온오프라인",
                "start_date": "2100-01-05",
                "end_date": "2100-01-29",
                "recruitment_deadline": "2099-12-04",
                "curriculum_count": 2,
                "duration_label": "4주",
                "days_until_deadline": days_left,
                "d_day_label": f"D-{days_left}",
                "is_closing_soon": False,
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
@pytest.mark.parametrize("params", [{}, {"level": "INTRODUCTORY", "ordering": "title"}])
def test_list_query_count_does_not_grow_with_courses(
    client: Client,
    make_course: Callable[..., Course],
    django_assert_num_queries: DjangoAssertNumQueries,
    params: dict[str, str],
) -> None:
    for title in ("파이썬 기초", "Django 입문", "쿠버네티스 운영"):
        make_course(title, curriculum=("1강", "2강"))

    with django_assert_num_queries(2):
        response = client.get(LIST_URL, params)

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
def test_cached_first_page_matches_requested_first_page(
    client: Client, make_course: Callable[..., Course]
) -> None:
    for number in range(1, PAGE_SIZE + 2):
        make_course(f"교육 {number}")

    cached = client.get(LIST_URL).json()

    assert cached == client.get(LIST_URL, {"page": 1}).json()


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
def test_list_can_show_forty_courses_per_page(
    client: Client, make_course: Callable[..., Course]
) -> None:
    for number in range(1, LARGE_PAGE_SIZE + 2):
        make_course(f"교육 {number}")

    response = client.get(LIST_URL, {"page_size": LARGE_PAGE_SIZE})

    assert len(response.json()["results"]) == LARGE_PAGE_SIZE


@pytest.mark.django_db
def test_list_rejects_other_page_sizes(client: Client) -> None:
    response = client.get(LIST_URL, {"page_size": 50})

    assert response.status_code == 400
    assert response.json() == {"page_size": ["페이지 크기는 20, 40 중 하나여야 합니다."]}


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("search", "titles"),
    [
        ("파이썬", ["파이썬 기초", "파이썬 웹"]),
        ("파이썬 함수", ["파이썬 기초"]),
        ("django", ["파이썬 웹"]),
    ],
)
def test_search_finds_every_word_in_title_or_summary(
    listed_course_titles: Callable[..., list[str]],
    make_course: Callable[..., Course],
    search: str,
    titles: list[str],
) -> None:
    make_course("파이썬 기초", summary="변수와 함수를 배웁니다")
    make_course("파이썬 웹", summary="Django로 서비스를 만듭니다")
    make_course("자바 기초", summary="객체와 함수를 배웁니다")

    assert listed_course_titles({"search": search}) == titles


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("params", "titles"),
    [
        ({"category": ["프로그래밍", "데이터"]}, ["가", "나", "라"]),
        ({"category": ["프로그래밍", "데이터"], "level": "INTRODUCTORY"}, ["가", "라"]),
        ({"level": "INTRODUCTORY", "delivery_mode": ["OFFLINE", "BLENDED"]}, ["다", "라"]),
    ],
)
def test_filters_combine_with_or_inside_and_and_across(
    listed_course_titles: Callable[..., list[str]],
    make_course: Callable[..., Course],
    params: dict[str, str | list[str]],
    titles: list[str],
) -> None:
    make_course("가", category="프로그래밍", level=INTRODUCTORY, delivery_mode=DeliveryMode.ONLINE)
    make_course(
        "나", category="데이터", level=CourseLevel.BEGINNER, delivery_mode=DeliveryMode.ONLINE
    )
    make_course("다", category="웹 개발", level=INTRODUCTORY, delivery_mode=DeliveryMode.OFFLINE)
    make_course("라", category="데이터", level=INTRODUCTORY, delivery_mode=DeliveryMode.BLENDED)

    assert listed_course_titles(params) == titles


@pytest.mark.django_db
def test_closing_soon_keeps_deadlines_up_to_seven_days_away(
    listed_course_titles: Callable[..., list[str]], make_course: Callable[..., Course]
) -> None:
    today = timezone.localdate()
    for days_left in (0, 7, 8):
        make_course(f"D-{days_left}", recruitment_deadline=today + dt.timedelta(days=days_left))

    assert listed_course_titles({"closing_soon": "true"}) == ["D-0", "D-7"]


@pytest.mark.django_db
def test_list_item_marks_closing_soon_with_days_left(
    client: Client, make_course: Callable[..., Course]
) -> None:
    today = timezone.localdate()
    for days_left in (0, 7, 8):
        make_course(f"D-{days_left}", recruitment_deadline=today + dt.timedelta(days=days_left))

    results = client.get(LIST_URL, {"ordering": "recruitment_deadline"}).json()["results"]

    assert [(item["days_until_deadline"], item["is_closing_soon"]) for item in results] == [
        (0, True),
        (7, True),
        (8, False),
    ]


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("ordering", "slugs"),
    [
        ({}, ["나", "나-2", "다", "가"]),
        ({"ordering": "recruitment_deadline"}, ["다", "나", "나-2", "가"]),
        ({"ordering": "-created_at"}, ["가", "다", "나", "나-2"]),
        ({"ordering": "title"}, ["가", "나", "나-2", "다"]),
    ],
)
def test_orderings_break_ties_by_registration_order(
    client: Client, make_course: Callable[..., Course], ordering: dict[str, str], slugs: list[str]
) -> None:
    today = timezone.localdate()
    now = timezone.now()
    for title, days_left, hours_ago in (("나", 10, 2), ("다", 5, 1), ("나", 10, 2), ("가", 30, 0)):
        course = make_course(title, recruitment_deadline=today + dt.timedelta(days=days_left))
        Course.objects.filter(pk=course.pk).update(created_at=now - dt.timedelta(hours=hours_ago))

    response = client.get(LIST_URL, ordering)

    assert [course["slug"] for course in response.json()["results"]] == slugs


@pytest.mark.django_db
def test_closed_courses_are_left_out_from_list_and_facets(
    client: Client,
    listed_course_titles: Callable[..., list[str]],
    make_course: Callable[..., Course],
) -> None:
    today = timezone.localdate()
    make_course("어제 마감", recruitment_deadline=today - dt.timedelta(days=1))
    make_course("오늘 마감", recruitment_deadline=today)

    assert listed_course_titles() == ["오늘 마감"]
    assert listed_course_titles({"search": "마감"}) == ["오늘 마감"]
    assert client.get(FACETS_URL).json()["count"] == 1


@pytest.mark.django_db
def test_cached_first_page_drops_course_after_its_deadline_day(
    listed_course_titles: Callable[..., list[str]],
    make_course: Callable[..., Course],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    make_course("오늘 마감", recruitment_deadline=timezone.localdate())
    assert listed_course_titles() == ["오늘 마감"]
    tomorrow = timezone.now() + dt.timedelta(days=1)

    monkeypatch.setattr(timezone, "now", lambda: tomorrow)

    assert listed_course_titles() == []


@pytest.mark.django_db
def test_invalid_filter_values_are_reported_per_parameter(client: Client) -> None:
    params = {
        "category": "없는-분야",
        "level": "EXPERT",
        "closing_soon": "maybe",
        "ordering": "price",
    }

    response = client.get(LIST_URL, params)

    assert response.status_code == 400
    assert set(response.json()) == {"category", "level", "closing_soon", "ordering"}


@pytest.mark.django_db
def test_blank_filter_values_mean_no_condition(
    listed_course_titles: Callable[..., list[str]], make_course: Callable[..., Course]
) -> None:
    make_course("파이썬 기초")
    make_course("Django 입문")
    blank = {
        "search": " ",
        "category": "",
        "level": "",
        "delivery_mode": "",
        "closing_soon": "",
        "ordering": "",
    }

    titles = listed_course_titles(blank)

    assert titles == ["파이썬 기초", "Django 입문"]


@pytest.mark.django_db
@pytest.mark.parametrize("url", [LIST_URL, FACETS_URL])
@pytest.mark.parametrize(
    ("length", "status_code"), [(SEARCH_MAX_LENGTH, 200), (SEARCH_MAX_LENGTH + 1, 400)]
)
def test_search_term_is_limited_in_length(
    client: Client, url: str, length: int, status_code: int
) -> None:
    response = client.get(url, {"search": "가" * length})

    assert response.status_code == status_code


@pytest.mark.django_db
def test_repeated_category_is_looked_up_once(
    client: Client,
    make_course: Callable[..., Course],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    make_course("파이썬 기초", category="프로그래밍")

    with django_assert_num_queries(3):
        response = client.get(LIST_URL, {"category": ["프로그래밍"] * 50})

    assert response.json()["count"] == 1


@pytest.mark.django_db
def test_facets_count_each_group_without_its_own_condition(
    client: Client,
    make_course: Callable[..., Course],
    make_category: Callable[[str], Category],
) -> None:
    today = timezone.localdate()
    soon = today + dt.timedelta(days=3)
    make_course("가", category="프로그래밍", recruitment_deadline=soon)
    make_course("나", category="데이터", level=CourseLevel.BEGINNER)
    make_course("다", category="데이터", delivery_mode=DeliveryMode.OFFLINE)
    make_course("라", category="웹 개발", level=CourseLevel.INTERMEDIATE, recruitment_deadline=soon)
    make_course("분류 전", category=None, level="", delivery_mode="")
    make_category("협업 도구")

    response = client.get(FACETS_URL, {"category": "데이터", "level": INTRODUCTORY})

    assert response.json() == {
        "count": 1,
        "category": {"프로그래밍": 1, "데이터": 1, "웹-개발": 0, "협업-도구": 0},
        "level": {"INTRODUCTORY": 1, "BEGINNER": 1, "INTERMEDIATE": 0},
        "delivery_mode": {"ONLINE": 0, "OFFLINE": 1, "BLENDED": 0},
        "closing_soon": 0,
    }


@pytest.mark.django_db
def test_facets_without_conditions_count_unclassified_courses_only_in_total(
    client: Client, make_course: Callable[..., Course]
) -> None:
    make_course("가", category="프로그래밍")
    make_course("분류 전", category=None, level="", delivery_mode="")

    facets = client.get(FACETS_URL).json()

    assert facets["count"] == 2
    assert facets["category"] == {"프로그래밍": 1}
    assert facets["level"] == {"INTRODUCTORY": 1, "BEGINNER": 0, "INTERMEDIATE": 0}


@pytest.mark.django_db
def test_facets_query_count_does_not_grow_with_courses(
    client: Client,
    make_course: Callable[..., Course],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    for title in ("파이썬 기초", "Django 입문", "쿠버네티스 운영"):
        make_course(title)

    with django_assert_num_queries(2):
        response = client.get(FACETS_URL, {"search": "파이썬", "closing_soon": "true"})

    assert response.status_code == 200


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
        "image_srcset": "",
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
def test_course_offers_resized_images_for_srcset(
    client: Client, course_with_image: Course, course_detail_url: Callable[[str], str]
) -> None:
    response = client.get(course_detail_url(course_with_image.slug))

    body = response.json()
    assert body["image"] == "/media/courses/cover-1280w.jpg"
    assert body["image_srcset"] == (
        "/media/courses/cover-480w.jpg 480w, "
        "/media/courses/cover-960w.jpg 960w, "
        "/media/courses/cover-1280w.jpg 1280w"
    )


@pytest.mark.django_db
def test_image_without_variants_is_offered_as_original(
    client: Client, make_course: Callable[..., Course]
) -> None:
    course = make_course("파이썬 기초")
    Course.objects.filter(pk=course.pk).update(image="courses/cover.png")

    response = client.get(LIST_URL)

    item = response.json()["results"][0]
    assert (item["image"], item["image_srcset"]) == ("/media/courses/cover.png", "")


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


@pytest.mark.django_db
def test_related_courses_are_open_courses_of_same_category_closing_soonest(
    client: Client, make_course: Callable[..., Course]
) -> None:
    today = timezone.localdate()
    course = make_course("기준 교육")
    for title, days_left in (
        ("열흘", 10),
        ("닷새 1", 5),
        ("스무날", 20),
        ("사흘", 3),
        ("닷새 2", 5),
    ):
        make_course(title, recruitment_deadline=today + dt.timedelta(days=days_left))
    make_course("어제 마감", recruitment_deadline=today - dt.timedelta(days=1))
    make_course("숨긴 교육", is_active=False)
    make_course("다른 분야", category="데이터")

    response = client.get(related_url(course.slug))

    assert [each["title"] for each in response.json()] == ["사흘", "닷새 1", "닷새 2", "열흘"]


@pytest.mark.django_db
@pytest.mark.parametrize("category", ["프로그래밍", None])
def test_related_courses_are_empty_without_other_courses_in_same_category(
    client: Client, make_course: Callable[..., Course], category: str | None
) -> None:
    course = make_course("기준 교육", category=category)
    make_course("다른 분야", category="데이터")
    make_course("분류 전", category=None)

    response = client.get(related_url(course.slug))

    assert (response.status_code, response.json()) == (200, [])


@pytest.mark.django_db
def test_related_courses_of_hidden_or_unknown_course_are_not_found(
    client: Client, make_course: Callable[..., Course]
) -> None:
    hidden = make_course("숨긴 교육", is_active=False)

    assert client.get(related_url(hidden.slug)).status_code == 404
    assert client.get(related_url("없는-교육")).status_code == 404
