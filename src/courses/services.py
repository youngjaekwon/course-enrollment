from typing import TYPE_CHECKING

from django.core.cache import cache
from django.shortcuts import get_object_or_404

from courses.models import Course

if TYPE_CHECKING:
    from collections.abc import Iterable

COURSE_CACHE_TIMEOUT = 60 * 10
ACTIVE_COURSES_KEY = "courses:active"


def course_detail_key(slug: str) -> str:
    return f"courses:detail:{slug}"


def active_courses() -> list[Course]:
    courses: list[Course] | None = cache.get(ACTIVE_COURSES_KEY)
    if courses is None:
        courses = list(Course.objects.active().with_category().with_curriculum_count())
        cache.set(ACTIVE_COURSES_KEY, courses, COURSE_CACHE_TIMEOUT)
    return courses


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
    cache.delete_many([ACTIVE_COURSES_KEY, *map(course_detail_key, slugs)])
