from rest_framework import generics

from courses.models import Course
from courses.schemas import course_detail_schema, course_list_schema
from courses.serializers import CourseDetailSerializer, CourseSummarySerializer


@course_list_schema
class CourseListView(generics.ListAPIView[Course]):
    queryset = Course.objects.active()
    serializer_class = CourseSummarySerializer


@course_detail_schema
class CourseDetailView(generics.RetrieveAPIView[Course]):
    queryset = Course.objects.active().with_curriculum()
    serializer_class = CourseDetailSerializer
    lookup_field = "slug"
