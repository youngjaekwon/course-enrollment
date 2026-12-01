from django.urls import path

from exports.api import (
    CsvExportView,
    SheetsExportDetailView,
    SheetsExportListView,
    SheetsExportView,
)

app_name = "exports"

urlpatterns = [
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
