from django.urls import path

from courses import views
from courses.api import (
    CourseDetailView,
    CourseFacetsView,
    CourseListView,
    RelatedCourseListView,
)

app_name = "courses"

urlpatterns = [
    path("", views.course_list, name="list"),
    path("courses/<str:slug>/", views.course_detail, name="detail"),
    path("api/courses/", CourseListView.as_view(), name="api-list"),
    path("api/course-facets/", CourseFacetsView.as_view(), name="api-facets"),
    path("api/courses/<str:slug>/", CourseDetailView.as_view(), name="api-detail"),
    path(
        "api/courses/<str:slug>/related/",
        RelatedCourseListView.as_view(),
        name="api-related",
    ),
]
