from django.urls import path

from applications.api import (
    AdminApplicationDetailView,
    AdminApplicationListView,
    ApplicationCreateView,
)

app_name = "applications"

urlpatterns = [
    path("api/applications/", ApplicationCreateView.as_view(), name="api-create"),
    path("api/admin/applications/", AdminApplicationListView.as_view(), name="api-admin-list"),
    path(
        "api/admin/applications/<uuid:public_id>/",
        AdminApplicationDetailView.as_view(),
        name="api-admin-detail",
    ),
]
