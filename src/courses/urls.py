from django.urls import path

from courses.api import CourseDetailView, CourseFacetsView, CourseListView

app_name = "courses"

urlpatterns = [
    path("api/courses/", CourseListView.as_view(), name="api-list"),
    path("api/course-facets/", CourseFacetsView.as_view(), name="api-facets"),
    path("api/courses/<str:slug>/", CourseDetailView.as_view(), name="api-detail"),
]
