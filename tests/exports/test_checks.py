from typing import TYPE_CHECKING

from django.core.checks import run_checks

if TYPE_CHECKING:
    from pytest_django.fixtures import Settings


def sheets_export_check_ids() -> list[str | None]:
    return [message.id for message in run_checks() if message.id == "exports.I001"]


def test_disabled_sheets_export_is_reported_as_info(settings: Settings) -> None:
    settings.GOOGLE_SERVICE_ACCOUNT_JSON = ""
    settings.GOOGLE_SHEETS_SPREADSHEET_ID = "spreadsheet-id"

    assert sheets_export_check_ids() == ["exports.I001"]


def test_configured_sheets_export_is_not_reported(settings: Settings) -> None:
    settings.GOOGLE_SERVICE_ACCOUNT_JSON = '{"type": "service_account"}'
    settings.GOOGLE_SHEETS_SPREADSHEET_ID = "spreadsheet-id"

    assert sheets_export_check_ids() == []
