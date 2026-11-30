from django.urls import path

from exports.api import SheetsExportView

app_name = "exports"

urlpatterns = [
    path("api/admin/applications/export/", SheetsExportView.as_view(), name="api-sheets"),
]
