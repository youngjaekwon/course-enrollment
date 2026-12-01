from typing import TYPE_CHECKING, cast

from django.core.paginator import Paginator
from django.shortcuts import redirect, render
from django.utils import timezone

from courses.models import RELATED_COURSE_LIMIT, Category, Course, CourseLevel, DeliveryMode
from courses.serializers import (
    COURSE_ORDERINGS,
    COURSE_PAGE_SIZES,
    CourseListPageSerializer,
)
from courses.services import CourseFacets, course_facets, first_course_page, get_active_course

if TYPE_CHECKING:
    from django.http import HttpRequest, HttpResponse


FILTER_GROUP_LABELS = {"category": "분야", "level": "난이도", "delivery_mode": "진행 방식"}

type FilterOption = tuple[str, str, int, bool]


def filter_options(
    categories: list[Category], facets: CourseFacets, chosen: dict[str, set[str]]
) -> dict[str, list[FilterOption]]:
    choices = {
        "category": [(category.slug, category.name) for category in categories],
        "level": CourseLevel.choices,
        "delivery_mode": DeliveryMode.choices,
    }
    options = {}
    for name, group in choices.items():
        counts = cast("dict[str, int]", facets[name])
        options[name] = [
            (value, label, counts.get(value, 0), value in chosen[name]) for value, label in group
        ]
    return options


def condition_chips(
    search: str, options: dict[str, list[FilterOption]], *, closing_soon: bool
) -> list[tuple[str, str, str]]:
    chips = [("search", search, f"검색어: {search}")] if search else []
    chips += [
        (name, value, f"{FILTER_GROUP_LABELS[name]}: {label}")
        for name, group in options.items()
        for value, label, _, checked in group
        if checked
    ]
    if closing_soon:
        chips.append(("closing_soon", "true", "마감 임박"))
    return chips


def course_list(request: HttpRequest) -> HttpResponse:
    filters = CourseListPageSerializer(data=request.GET)
    if not filters.is_valid():
        return redirect("courses:list")
    selected = filters.validated_data
    conditions = filters.conditions()
    page_size = selected.get("page_size", COURSE_PAGE_SIZES[0])
    courses = (
        Course.objects.listed().filter(*conditions.values()).sorted_by(selected.get("ordering"))
    )
    if request.GET:
        page = Paginator(range(courses.count()), page_size).get_page(request.GET.get("page"))
        rows = list(courses[(page.number - 1) * page_size : page.number * page_size])
    else:
        rows, count = first_course_page(courses, page_size)
        page = Paginator(range(count), page_size).get_page(1)
    chosen = {
        "category": {category.slug for category in selected.get("category", ())},
        "level": set(selected.get("level", ())),
        "delivery_mode": set(selected.get("delivery_mode", ())),
    }
    categories = list(Category.objects.all())
    facets = course_facets(conditions)
    options = filter_options(categories, facets, chosen)
    search = selected.get("search", "")
    context = {
        "page": page,
        "courses": rows,
        "facets": facets,
        "options": options,
        "chips": condition_chips(search, options, closing_soon=selected.get("closing_soon", False)),
        "search": search,
        "ordering": selected.get("ordering", ""),
        "closing_soon": selected.get("closing_soon", False),
        "has_conditions": bool(conditions),
        "current_category": next(iter(chosen["category"])) if len(chosen["category"]) == 1 else "",
        "all_categories": not chosen["category"],
        "categories": categories,
        "orderings": COURSE_ORDERINGS,
        "page_sizes": COURSE_PAGE_SIZES,
        "today": timezone.localdate(),
    }
    return render(request, "courses/list.html", context)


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
