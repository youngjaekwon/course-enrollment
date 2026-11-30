from rest_framework import generics

from courses.models import Course
from courses.serializers import CourseDetailSerializer, CourseSummarySerializer


class CourseListView(generics.ListAPIView[Course]):
    queryset = Course.objects.active()
    serializer_class = CourseSummarySerializer


class CourseDetailView(generics.RetrieveAPIView[Course]):
    queryset = Course.objects.active().with_curriculum()
    serializer_class = CourseDetailSerializer
    lookup_field = "slug"
