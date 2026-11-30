from typing import TYPE_CHECKING, override

from django.http import HttpResponse
from django.urls import reverse
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import NotFound
from rest_framework.negotiation import DefaultContentNegotiation
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from applications.api import AdminApplicationQueryView
from exports.models import SheetsExport
from exports.schemas import csv_export_schema, sheets_export_detail_schema, sheets_export_schema
from exports.serializers import ExportFilterSerializer, SheetsExportSerializer
from exports.services import sheets_export_enabled, write_csv
from exports.tasks import write_sheets_export

if TYPE_CHECKING:
    from collections.abc import Iterable

    from rest_framework.renderers import BaseRenderer
    from rest_framework.request import Request

SHEETS_EXPORT_DISABLED_MESSAGE = (
    "Google Sheets 연동이 설정되지 않았습니다. "
    "GOOGLE_SERVICE_ACCOUNT_JSON과 GOOGLE_SHEETS_SPREADSHEET_ID를 설정하면 켜집니다."
)
EXCEL_UTF8_BOM = "\ufeff"


class IgnoreAcceptHeader(DefaultContentNegotiation):
    @override
    def select_renderer(
        self, request: Request, renderers: Iterable[BaseRenderer], format_suffix: str | None = None
    ) -> tuple[BaseRenderer, str]:
        renderer = next(iter(renderers))
        return renderer, renderer.media_type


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


@csv_export_schema
class CsvExportView(AdminApplicationQueryView):
    filter_serializer_class = ExportFilterSerializer
    content_negotiation_class = IgnoreAcceptHeader

    def get(self, _request: Request) -> HttpResponse:
        filename = f"applications-{timezone.localtime():%Y%m%d-%H%M%S}.csv"
        response = HttpResponse(
            content_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
        response.write(EXCEL_UTF8_BOM)
        write_csv(self.filter_queryset(self.get_queryset()), response)
        return response
