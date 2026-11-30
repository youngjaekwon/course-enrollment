from django.core.checks import CheckMessage, Info, register

from exports.services import sheets_export_enabled


@register()
def sheets_export_status(**_kwargs: object) -> list[CheckMessage]:
    if sheets_export_enabled():
        return []
    return [
        Info(
            "Google Sheets 내보내기가 꺼져 있습니다.",
            hint="GOOGLE_SERVICE_ACCOUNT_JSON과 GOOGLE_SHEETS_SPREADSHEET_ID를 설정하면 켜집니다.",
            id="exports.I001",
        )
    ]
