from django.core.checks import CheckMessage, Info, register

from exports.services import SHEETS_EXPORT_ENABLE_HINT, sheets_export_enabled


@register()
def sheets_export_status(**_kwargs: object) -> list[CheckMessage]:
    if sheets_export_enabled():
        return []
    return [
        Info(
            "Google Sheets 내보내기가 꺼져 있습니다.",
            hint=SHEETS_EXPORT_ENABLE_HINT,
            id="exports.I001",
        )
    ]
