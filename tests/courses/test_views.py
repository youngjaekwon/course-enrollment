import datetime as dt
import re
from typing import TYPE_CHECKING

import pytest
from django.urls import reverse
from django.utils import timezone
from pytest_django.asserts import assertInHTML

from common.frontend import korean_date, korean_period
from courses.models import CourseLevel
from courses.serializers import SEARCH_MAX_LENGTH

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.test import Client
    from pytest_django import DjangoAssertNumQueries

    from courses.models import Course

pytestmark = pytest.mark.django_db

LIST_URL = "/"


def list_page(client: Client, params: dict[str, str] | None = None) -> str:
    response = client.get(LIST_URL, params)
    assert response.status_code == 200
    return response.content.decode()


def listed_titles(page: str) -> list[str]:
    return re.findall(
        r'class="course-list-row__title"\s+href="[^"]*"\s+data-slot="title"\s+data-detail-link>([^<]+)<',
        page,
    )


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

    assertInHTML("<title>파이썬 기초 | 아카데미</title>", page)
    assertInHTML('<meta name="description" content="코딩이 처음인 분을 위한 교육입니다.">', page)
    assertInHTML('<span class="tag">프로그래밍</span><span class="tag">온라인</span>', page)
    assertInHTML('<span class="tag tag--urgent">마감 임박</span>', page)
    assertInHTML("<dt>난이도</dt><dd>초급</dd>", page)
    assertInHTML(f"<dd>4주, {korean_period(start, course.end_date)}</dd>", page)
    assertInHTML('<strong class="course-detail__d-day">D-3</strong>', page)
    assertInHTML("<dt>구성</dt><dd>2개 과정</dd>", page)
    assert '<span class="course-detail__lesson-number">02</span>변수와 자료형' in page


def test_detail_page_shows_resized_image_and_shares_largest(
    client: Client, course_with_image: Course
) -> None:
    page = detail_page(client, course_with_image)

    assert re.search(
        r'src="/media/courses/cover-1280w\.jpg"\s+'
        r'srcset="/media/courses/cover-480w\.jpg 480w, [^"]+ 1280w"\s+'
        r'sizes="\(min-width: 1024px\) 480px, \(min-width: 768px\) 340px, 100vw"',
        page,
    )
    assertInHTML(
        '<meta property="og:image" content="http://testserver/media/courses/cover-1280w.jpg">',
        page,
    )


@pytest.mark.usefixtures("course_with_image")
def test_list_row_shows_resized_image(client: Client) -> None:
    page = list_page(client)

    assert re.search(
        r'srcset="/media/courses/cover-480w\.jpg 480w, [^"]+"\s+'
        r'sizes="\(min-width: 1024px\) 200px, \(min-width: 768px\) 160px, 120px"',
        page,
    )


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

    assertInHTML(f"<dd>3일, {korean_period(start, course.end_date)}</dd>", page)


def test_deadline_and_period_across_years_read_the_same_on_list_detail_and_apply_pages(
    client: Client, make_course: Callable[..., Course]
) -> None:
    next_year = timezone.localdate().year + 1
    deadline = dt.date(next_year, 1, 4)
    start = dt.date(next_year, 12, 28)
    end = dt.date(next_year + 1, 1, 8)
    course = make_course(
        "파이썬 기초", recruitment_deadline=deadline, start_date=start, end_date=end
    )

    pages = {
        "list": list_page(client),
        "detail": detail_page(client, course),
        "apply": client.get(
            reverse("applications:apply", kwargs={"slug": course.slug})
        ).content.decode(),
    }

    d_day = f"D-{(deadline - timezone.localdate()).days}"
    for page in pages.values():
        assert korean_date(deadline) in page
        assert f">{d_day}</strong>" in page
    for name in ("detail", "apply"):
        assert f"{korean_date(start)} ~ {korean_date(end)}" in pages[name]


def test_detail_page_links_to_category_and_apply_page(
    client: Client, make_course: Callable[..., Course]
) -> None:
    course = make_course("파이썬 기초")
    course_url = reverse("courses:detail", kwargs={"slug": course.slug})

    page = detail_page(client, course)

    assert (
        '<a href="/?category=%ED%94%84%EB%A1%9C%EA%B7%B8%EB%9E%98%EB%B0%8D">프로그래밍</a>' in page
    )
    assertInHTML(f'<a class="button button--primary" href="{course_url}apply/">신청하기</a>', page)
    assertInHTML(f'<meta property="og:url" content="http://testserver{course_url}">', page)


def test_detail_page_without_classification_shows_it_as_undecided(
    client: Client, make_course: Callable[..., Course]
) -> None:
    course = make_course("파이썬 기초", category=None, level="", delivery_mode="")

    page = detail_page(client, course)

    assertInHTML("<dt>분야</dt><dd>미정</dd>", page)
    assertInHTML("<dt>난이도</dt><dd>미정</dd>", page)
    assert 'class="tag"' not in page


def test_closed_course_cannot_be_applied_for(
    client: Client, make_course: Callable[..., Course]
) -> None:
    yesterday = timezone.localdate() - dt.timedelta(days=1)
    course = make_course("파이썬 기초", recruitment_deadline=yesterday)

    page = detail_page(client, course)

    assert "신청하기" not in page
    assertInHTML('<span class="button button--primary" aria-disabled="true">모집 마감</span>', page)
    assert "모집이 마감된 교육입니다." in page


def test_detail_page_shows_related_courses_in_same_category(
    client: Client, make_course: Callable[..., Course]
) -> None:
    course = make_course("파이썬 기초")
    make_course("Django 입문")
    make_course("데이터 분석", category="데이터")

    page = detail_page(client, course)

    assertInHTML('<span class="course-detail__related-title">Django 입문</span>', page)
    assert "데이터 분석" not in page


def test_detail_page_hides_related_section_without_related_courses(
    client: Client, make_course: Callable[..., Course]
) -> None:
    course = make_course("파이썬 기초")

    page = detail_page(client, course)

    assert 'id="related"' not in page
    assert 'href="#related"' not in page


def test_hidden_or_unknown_course_page_is_not_found(
    client: Client, make_course: Callable[..., Course]
) -> None:
    hidden = make_course("파이썬 기초", is_active=False)

    for slug in (hidden.slug, "없는-교육"):
        assert client.get(reverse("courses:detail", kwargs={"slug": slug})).status_code == 404


def test_list_page_shows_only_public_recruiting_courses(
    client: Client, make_course: Callable[..., Course]
) -> None:
    yesterday = timezone.localdate() - dt.timedelta(days=1)
    make_course("파이썬 기초")
    make_course("비공개 교육", is_active=False)
    make_course("마감된 교육", recruitment_deadline=yesterday)

    page = list_page(client)

    assert listed_titles(page) == ["파이썬 기초"]
    assert "총 <strong data-total>1</strong>건" in page


def test_list_row_links_to_course_and_apply_pages(
    client: Client, make_course: Callable[..., Course]
) -> None:
    course = make_course("파이썬 기초", curriculum=("변수", "함수"))
    course_url = reverse("courses:detail", kwargs={"slug": course.slug})

    page = list_page(client)

    assert re.search(rf'class="course-list-row__title"\s+href="{course_url}"', page)
    assert re.search(rf'href="{course_url}apply/"\s+data-apply-link>신청하기<', page)
    assertInHTML(
        '<p class="course-list-row__meta" data-slot="meta">입문 | 5주 | 2개 과정</p>', page
    )


def test_course_without_curriculum_shows_no_curriculum_count(
    client: Client, make_course: Callable[..., Course]
) -> None:
    course = make_course("파이썬 기초")

    listing = list_page(client)
    detail = detail_page(client, course)

    assertInHTML('<p class="course-list-row__meta" data-slot="meta">입문 | 5주</p>', listing)
    assert "<dt>구성</dt>" not in detail
    assert '<p class="course-detail__empty">커리큘럼을 준비하고 있습니다.</p>' in detail
    for page in (listing, detail):
        assert "개 과정" not in page


def test_list_row_links_name_their_course(
    client: Client, make_course: Callable[..., Course]
) -> None:
    course = make_course("파이썬 기초")
    course_url = reverse("courses:detail", kwargs={"slug": course.slug})
    course_title = (
        '<span class="visually-hidden">: <span data-slot="title">파이썬 기초</span></span>'
    )

    page = list_page(client)

    assertInHTML(
        f'<a class="button button--primary button--small" href="{course_url}apply/"'
        f" data-apply-link>신청하기{course_title}</a>",
        page,
    )
    assertInHTML(
        f'<a class="button button--outline button--small" href="{course_url}" data-detail-link>'
        f"자세히 보기{course_title}</a>",
        page,
    )


def test_list_page_renders_conditions_from_query(
    client: Client, make_course: Callable[..., Course]
) -> None:
    make_course("파이썬 기초")
    make_course("파이썬 심화", level=CourseLevel.INTERMEDIATE)
    make_course("데이터 분석", category="데이터")

    page = list_page(client, {"search": "파이썬", "level": "INTRODUCTORY", "ordering": "title"})

    assert listed_titles(page) == ["파이썬 기초"]
    assertInHTML(
        '<h1 class="course-list__title visually-hidden" data-title>'
        "\u2018파이썬\u2019 검색 결과</h1>",
        page,
    )
    assert re.search(r'value="INTRODUCTORY"\s+data-label="입문" checked>', page)
    assertInHTML('<span data-slot="label">난이도: 입문</span>', page)
    assert re.search(r'data-ordering="title"\s+aria-current="true">이름순</a>', page)
    assert re.search(r'name="search"\s+value="파이썬"\s+maxlength="100"', page)


def test_list_page_counts_courses_for_each_condition(
    client: Client, make_course: Callable[..., Course]
) -> None:
    make_course("파이썬 기초")
    make_course("데이터 분석", category="데이터")

    page = list_page(client, {"category": "데이터"})

    assertInHTML('<span data-count="category:프로그래밍">1</span>', page)
    assertInHTML('<span data-count="level:INTRODUCTORY">1</span>', page)
    assertInHTML(
        '<a class="tabs__item" href="/?category=%EB%8D%B0%EC%9D%B4%ED%84%B0" aria-current="page">'
        "데이터</a>",
        page,
    )


def test_header_search_accepts_api_search_length(client: Client) -> None:
    page = list_page(client)

    assert re.search(rf'maxlength="{SEARCH_MAX_LENGTH}"\s+aria-label="교육 검색어"', page)


def test_list_page_splits_courses_into_pages(
    client: Client, make_course: Callable[..., Course]
) -> None:
    for number in range(21):
        make_course(f"교육 {number:02d}")

    second_page = list_page(client, {"page": "2"})
    larger_page = list_page(client, {"page_size": "40"})

    assert listed_titles(second_page) == ["교육 20"]
    assertInHTML('<span class="course-list__range" data-range>21\u201321 / 21</span>', second_page)
    assert len(listed_titles(larger_page)) == 21


def test_list_page_without_query_uses_cached_first_page(
    client: Client,
    make_course: Callable[..., Course],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    make_course("파이썬 기초")
    list_page(client)

    with django_assert_num_queries(3):
        page = list_page(client)

    assert listed_titles(page) == ["파이썬 기초"]


def test_invalid_condition_redirects_to_list_without_conditions(client: Client) -> None:
    response = client.get(LIST_URL, {"category": "없는-분야"})

    assert response.status_code == 302
    assert response["Location"] == LIST_URL


def test_list_page_explains_why_no_course_matches(
    client: Client, make_course: Callable[..., Course]
) -> None:
    make_course("파이썬 기초")

    page = list_page(client, {"search": "블록체인"})

    assert re.search(r'<div class="course-list__empty"\s+data-empty="filtered">', page)
    assert re.search(r'<div class="course-list__empty" hidden\s+data-empty="none">', page)


def test_list_page_tells_when_no_course_is_recruiting(client: Client) -> None:
    page = list_page(client)

    assert re.search(r'<div class="course-list__empty"\s+data-empty="none">', page)
    assert re.search(r'<div class="course-list__empty" hidden\s+data-empty="filtered">', page)
