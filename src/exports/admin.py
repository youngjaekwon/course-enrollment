from typing import TYPE_CHECKING, override

from django.contrib import admin
from django.utils.html import format_html

from exports.models import SheetsExport

if TYPE_CHECKING:
    from django.http import HttpRequest
    from django.utils.safestring import SafeString


@admin.register(SheetsExport)
class SheetsExportAdmin(admin.ModelAdmin[SheetsExport]):
    list_display = ("created_at", "status", "application_count", "worksheet_link", "error")
    list_filter = ("status",)
    fields = (
        "public_id",
        "created_at",
        "status",
        "application_count",
        "worksheet_link",
        "error",
    )
    readonly_fields = fields

    @admin.display(description="시트")
    def worksheet_link(self, export: SheetsExport) -> SafeString | str:
        if not export.worksheet_url:
            return "-"
        return format_html(
            '<a href="{}" target="_blank" rel="noopener">{}</a>',
            export.worksheet_url,
            export.worksheet_title,
        )

    @override
    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    @override
    def has_change_permission(self, request: HttpRequest, obj: SheetsExport | None = None) -> bool:
        return False
