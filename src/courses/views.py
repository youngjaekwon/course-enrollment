from typing import TYPE_CHECKING

from django.shortcuts import render

from courses.models import RELATED_COURSE_LIMIT, Category, Course
from courses.services import get_active_course

if TYPE_CHECKING:
    from django.http import HttpRequest, HttpResponse


def course_detail(request: HttpRequest, slug: str) -> HttpResponse:
    course = get_active_course(slug)
    related = Course.objects.related_to(course).with_category()[:RELATED_COURSE_LIMIT]
    context = {
        "course": course,
        "curriculum": course.curriculum_items.all(),
        "related_courses": related,
        "categories": Category.objects.all(),
        "page_url": request.build_absolute_uri(request.path),
        "image_url": request.build_absolute_uri(course.image.url) if course.image else "",
    }
    return render(request, "courses/detail.html", context)
