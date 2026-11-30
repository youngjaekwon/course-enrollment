from django.urls import path

from applications.api import ApplicationCreateView

app_name = "applications"

urlpatterns = [
    path("api/applications/", ApplicationCreateView.as_view(), name="api-create"),
]
