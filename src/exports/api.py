from typing import TYPE_CHECKING

from rest_framework import status
from rest_framework.exceptions import APIException, NotFound
from rest_framework.response import Response

from applications.api import AdminApplicationQueryView
from exports.schemas import sheets_export_schema
from exports.serializers import ExportFilterSerializer
from exports.services import SheetsExportError, export_to_new_worksheet, sheets_export_enabled

if TYPE_CHECKING:
    from rest_framework.request import Request

SHEETS_EXPORT_DISABLED_MESSAGE = (
    "Google Sheets 연동이 설정되지 않았습니다. "
    "GOOGLE_SERVICE_ACCOUNT_JSON과 GOOGLE_SHEETS_SPREADSHEET_ID를 설정하면 켜집니다."
)


class SheetsExportFailed(APIException):
    status_code = status.HTTP_502_BAD_GATEWAY


@sheets_export_schema
class SheetsExportView(AdminApplicationQueryView):
    filter_serializer_class = ExportFilterSerializer

    def post(self, _request: Request) -> Response:
        if not sheets_export_enabled():
            raise NotFound(SHEETS_EXPORT_DISABLED_MESSAGE)
        applications = list(self.filter_queryset(self.get_queryset()))
        try:
            worksheet = export_to_new_worksheet(applications)
        except SheetsExportError as error:
            raise SheetsExportFailed(str(error)) from error
        return Response(
            {"title": worksheet.title, "url": worksheet.url, "count": len(applications)},
            status=status.HTTP_201_CREATED,
        )
