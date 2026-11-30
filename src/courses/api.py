from typing import TYPE_CHECKING, override

from rest_framework import generics

from courses.models import Course
from courses.schemas import course_detail_schema, course_list_schema
from courses.serializers import CourseDetailSerializer, CourseSummarySerializer
from courses.services import active_courses, get_active_course

if TYPE_CHECKING:
    from rest_framework.request import Request
    from rest_framework.response import Response


@course_list_schema
class CourseListView(generics.ListAPIView[Course]):
    serializer_class = CourseSummarySerializer

    @override
    def list(self, request: Request, *args: object, **kwargs: object) -> Response:
        page = self.paginate_queryset(active_courses())
        return self.get_paginated_response(self.get_serializer(page, many=True).data)


@course_detail_schema
class CourseDetailView(generics.RetrieveAPIView[Course]):
    serializer_class = CourseDetailSerializer

    @override
    def get_object(self) -> Course:
        course = get_active_course(self.kwargs["slug"])
        self.check_object_permissions(self.request, course)
        return course
