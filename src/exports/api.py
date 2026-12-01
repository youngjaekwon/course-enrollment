from typing import TYPE_CHECKING, ClassVar, override

from django.http import HttpResponse
from django.urls import reverse
from django.utils import timezone
from rest_framework import mixins, status
from rest_framework.exceptions import NotFound
from rest_framework.negotiation import DefaultContentNegotiation
from rest_framework.response import Response

from applications.api import AdminApplicationQueryView
from common.api import AdminAPIView
from exports.models import SheetsExport
from exports.schemas import (
    csv_export_schema,
    sheets_export_detail_schema,
    sheets_export_list_schema,
    sheets_export_schema,
)
from exports.serializers import ExportFilterSerializer, SheetsExportSerializer
from exports.services import SHEETS_EXPORT_ENABLE_HINT, sheets_export_enabled, write_csv
from exports.tasks import write_sheets_export

if TYPE_CHECKING:
    from collections.abc import Iterable

    from rest_framework.renderers import BaseRenderer
    from rest_framework.request import Request

    from common.api import PermissionsByMethod

SHEETS_EXPORT_DISABLED_MESSAGE = (
    f"Google Sheets 연동이 설정되지 않았습니다. {SHEETS_EXPORT_ENABLE_HINT}"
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
    required_permissions: ClassVar[PermissionsByMethod] = {
        "POST": ("applications.view_application", "exports.add_sheetsexport"),
    }

    def post(self, _request: Request) -> Response:
        if not sheets_export_enabled():
            raise NotFound(SHEETS_EXPORT_DISABLED_MESSAGE)
        filtered = self.get_queryset()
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


@sheets_export_list_schema
class SheetsExportListView(mixins.ListModelMixin, AdminAPIView[SheetsExport]):
    serializer_class = SheetsExportSerializer
    queryset = SheetsExport.objects.all()
    required_permissions: ClassVar[PermissionsByMethod] = {"GET": ("exports.view_sheetsexport",)}

    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        return self.list(request, *args, **kwargs)


@sheets_export_detail_schema
class SheetsExportDetailView(mixins.RetrieveModelMixin, AdminAPIView[SheetsExport]):
    serializer_class = SheetsExportSerializer
    queryset = SheetsExport.objects.all()
    lookup_field = "public_id"
    required_permissions: ClassVar[PermissionsByMethod] = {"GET": ("exports.view_sheetsexport",)}

    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        return self.retrieve(request, *args, **kwargs)


@csv_export_schema
class CsvExportView(AdminApplicationQueryView):
    required_permissions: ClassVar[PermissionsByMethod] = {
        "GET": ("applications.view_application",)
    }
    filter_serializer_class = ExportFilterSerializer
    content_negotiation_class = IgnoreAcceptHeader

    def get(self, _request: Request) -> HttpResponse:
        filename = f"applications-{timezone.localtime():%Y%m%d-%H%M%S}.csv"
        response = HttpResponse(
            content_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
        response.write(EXCEL_UTF8_BOM)
        write_csv(self.get_queryset(), response)
        return response
