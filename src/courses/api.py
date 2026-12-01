from typing import TYPE_CHECKING, override

from rest_framework import generics
from rest_framework.response import Response
from rest_framework.utils.urls import replace_query_param
from rest_framework.views import APIView

from common.pagination import PageSizeChoicesPagination
from courses.models import RELATED_COURSE_LIMIT, Course
from courses.schemas import (
    course_detail_schema,
    course_facets_schema,
    course_list_schema,
    related_course_list_schema,
)
from courses.serializers import (
    CourseDetailSerializer,
    CourseFacetsSerializer,
    CourseFilterSerializer,
    CourseListFilterSerializer,
    CourseSummarySerializer,
)
from courses.services import course_facets, first_course_page, get_active_course

if TYPE_CHECKING:
    from django.db.models import QuerySet
    from rest_framework.request import Request


class CoursePagination(PageSizeChoicesPagination):
    page_size_choices = (20, 40)


@course_list_schema
class CourseListView(generics.ListAPIView[Course]):
    serializer_class = CourseSummarySerializer
    pagination_class = CoursePagination

    @override
    def get_queryset(self) -> QuerySet[Course]:
        filters = CourseListFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        courses = (
            Course.objects.active()
            .recruiting()
            .filter(*filters.conditions().values())
            .with_category()
            .with_curriculum_count()
        )
        return courses.sorted_by(filters.validated_data.get("ordering"))

    @override
    def list(self, request: Request, *args: object, **kwargs: object) -> Response:
        if request.query_params:
            return super().list(request, *args, **kwargs)
        courses, count = first_course_page(self.get_queryset(), CoursePagination.page_size)
        has_next_page = count > len(courses)
        next_url = replace_query_param(
            request.build_absolute_uri(), CoursePagination.page_query_param, 2
        )
        return Response(
            {
                "count": count,
                "next": next_url if has_next_page else None,
                "previous": None,
                "results": self.get_serializer(courses, many=True).data,
            }
        )


@course_facets_schema
class CourseFacetsView(APIView):
    def get(self, request: Request) -> Response:
        filters = CourseFilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)
        return Response(CourseFacetsSerializer(course_facets(filters.conditions())).data)


@course_detail_schema
class CourseDetailView(generics.RetrieveAPIView[Course]):
    serializer_class = CourseDetailSerializer

    @override
    def get_object(self) -> Course:
        course = get_active_course(self.kwargs["slug"])
        self.check_object_permissions(self.request, course)
        return course


@related_course_list_schema
class RelatedCourseListView(generics.ListAPIView[Course]):
    serializer_class = CourseSummarySerializer
    pagination_class = None

    @override
    def get_queryset(self) -> QuerySet[Course]:
        course = get_active_course(self.kwargs["slug"])
        related = Course.objects.related_to(course).with_category().with_curriculum_count()
        return related[:RELATED_COURSE_LIMIT]
