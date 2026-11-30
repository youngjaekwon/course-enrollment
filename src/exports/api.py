from typing import TYPE_CHECKING

from django.urls import reverse
from rest_framework import generics, status
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from applications.api import AdminApplicationQueryView
from exports.models import SheetsExport
from exports.schemas import sheets_export_detail_schema, sheets_export_schema
from exports.serializers import ExportFilterSerializer, SheetsExportSerializer
from exports.services import sheets_export_enabled
from exports.tasks import write_sheets_export

if TYPE_CHECKING:
    from rest_framework.request import Request

SHEETS_EXPORT_DISABLED_MESSAGE = (
    "Google Sheets 연동이 설정되지 않았습니다. "
    "GOOGLE_SERVICE_ACCOUNT_JSON과 GOOGLE_SHEETS_SPREADSHEET_ID를 설정하면 켜집니다."
)


@sheets_export_schema
class SheetsExportView(AdminApplicationQueryView):
    filter_serializer_class = ExportFilterSerializer

    def post(self, _request: Request) -> Response:
        if not sheets_export_enabled():
            raise NotFound(SHEETS_EXPORT_DISABLED_MESSAGE)
        filtered = self.filter_queryset(self.get_queryset())
        application_ids = list(filtered.values_list("pk", flat=True))
        export = SheetsExport.objects.create(application_count=len(application_ids))
        try:
            write_sheets_export.delay(export.pk, application_ids)
        except Exception:
            export.delete()
            raise
        return Response(
            SheetsExportSerializer(export).data,
            status=status.HTTP_202_ACCEPTED,
            headers={"Location": reverse("exports:api-sheets-detail", args=[export.public_id])},
        )


@sheets_export_detail_schema
class SheetsExportDetailView(generics.RetrieveAPIView[SheetsExport]):
    authentication_classes = (SessionAuthentication,)
    permission_classes = (IsAdminUser,)
    serializer_class = SheetsExportSerializer
    queryset = SheetsExport.objects.all()
    lookup_field = "public_id"
