from django.urls import path

from courses.api import CourseDetailView, CourseListView

app_name = "courses"

urlpatterns = [
    path("api/courses/", CourseListView.as_view(), name="api-list"),
    path("api/courses/<str:slug>/", CourseDetailView.as_view(), name="api-detail"),
]
