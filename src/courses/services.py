from functools import reduce
from operator import and_
from typing import TYPE_CHECKING

from django.core.cache import cache
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone

from courses.models import Category, Course, CourseLevel, DeliveryMode, closing_soon_condition

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping

    from django.db.models import QuerySet

type CourseFacets = dict[str, int | dict[str, int]]

COURSE_CACHE_TIMEOUT = 60 * 10
CHOICE_FACETS = {"level": CourseLevel.values, "delivery_mode": DeliveryMode.values}


def course_detail_key(slug: str) -> str:
    return f"courses:detail:{slug}"


def first_course_page_key() -> str:
    return f"courses:first-page:{timezone.localdate().isoformat()}"


def first_course_page(
    build_courses: Callable[[], QuerySet[Course]], size: int | None
) -> tuple[list[Course], int]:
    key = first_course_page_key()
    page: tuple[list[Course], int] | None = cache.get(key)
    if page is None:
        courses = build_courses()
        page = (list(courses[:size]), courses.count())
        cache.set(key, page, COURSE_CACHE_TIMEOUT)
    return page


def get_active_course(slug: str) -> Course:
    key = course_detail_key(slug)
    course: Course | None = cache.get(key)
    if course is None:
        course = get_object_or_404(
            Course.objects.active().with_category().with_curriculum(), slug=slug
        )
        cache.set(key, course, COURSE_CACHE_TIMEOUT)
    return course


def forget_courses(slugs: Iterable[str]) -> None:
    cache.delete_many([first_course_page_key(), *map(course_detail_key, slugs)])


def course_facets(conditions: Mapping[str, Q]) -> CourseFacets:
    def count_matching(condition: Q, *, ignoring: str = "") -> Count:
        others = (q for name, q in conditions.items() if name != ignoring)
        return Count("pk", filter=reduce(and_, others, condition) or None)

    categories = list(Category.objects.values_list("pk", "slug"))
    recruiting_courses = Course.objects.active().recruiting()
    counts = recruiting_courses.aggregate(
        count=count_matching(Q()),
        closing_soon=count_matching(closing_soon_condition(), ignoring="closing_soon"),
        **{
            f"category_{pk}": count_matching(Q(category=pk), ignoring="category")
            for pk, _ in categories
        },
        **{
            f"{facet}_{value}": count_matching(Q(**{facet: value}), ignoring=facet)
            for facet, values in CHOICE_FACETS.items()
            for value in values
        },
    )
    return {
        "count": counts["count"],
        "category": {slug: counts[f"category_{pk}"] for pk, slug in categories},
        **{
            facet: {value: counts[f"{facet}_{value}"] for value in values}
            for facet, values in CHOICE_FACETS.items()
        },
        "closing_soon": counts["closing_soon"],
    }
