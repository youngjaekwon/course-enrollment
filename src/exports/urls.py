from django.urls import path

from exports.api import (
    CsvExportView,
    SheetsExportDetailView,
    SheetsExportListView,
    SheetsExportView,
)
from exports.views import ExportListPageView

app_name = "exports"

urlpatterns = [
    path("manage/exports/", ExportListPageView.as_view(), name="manage-list"),
    path("api/admin/applications/export/", SheetsExportView.as_view(), name="api-sheets"),
    path(
        "api/admin/applications/export/history/",
        SheetsExportListView.as_view(),
        name="api-sheets-list",
    ),
    path(
        "api/admin/applications/export/<uuid:public_id>/",
        SheetsExportDetailView.as_view(),
        name="api-sheets-detail",
    ),
    path("api/admin/applications/export.csv", CsvExportView.as_view(), name="api-csv"),
]
