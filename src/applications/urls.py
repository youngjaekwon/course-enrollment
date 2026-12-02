from django.urls import path

from applications.api import (
    AdminApplicationBulkDeleteView,
    AdminApplicationBulkStatusView,
    AdminApplicationDetailView,
    AdminApplicationListView,
    AdminApplicationStatusCountsView,
    ApplicationCreateView,
)
from applications.views import ApplicationListPageView, apply_page

app_name = "applications"

urlpatterns = [
    path("courses/<str:slug>/apply/", apply_page, name="apply"),
    path(
        "courses/<str:slug>/apply/done/",
        apply_page,
        {"submitted": True},
        name="apply-done",
    ),
    path("manage/applications/", ApplicationListPageView.as_view(), name="manage-list"),
    path("api/applications/", ApplicationCreateView.as_view(), name="api-create"),
    path("api/admin/applications/", AdminApplicationListView.as_view(), name="api-admin-list"),
    path(
        "api/admin/applications/status-counts/",
        AdminApplicationStatusCountsView.as_view(),
        name="api-admin-status-counts",
    ),
    path(
        "api/admin/applications/bulk-status/",
        AdminApplicationBulkStatusView.as_view(),
        name="api-admin-bulk-status",
    ),
    path(
        "api/admin/applications/bulk-delete/",
        AdminApplicationBulkDeleteView.as_view(),
        name="api-admin-bulk-delete",
    ),
    path(
        "api/admin/applications/<uuid:public_id>/",
        AdminApplicationDetailView.as_view(),
        name="api-admin-detail",
    ),
]
