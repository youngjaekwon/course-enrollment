import json
from typing import TYPE_CHECKING

import gspread
import pytest

from tests.exports.fakes import SPREADSHEET_ID, FakeClient, FakeSpreadsheet

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pytest_django.fixtures import Settings


@pytest.fixture
def google_sheet(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> FakeSpreadsheet:
    spreadsheet = FakeSpreadsheet("exporter@project.iam.gserviceaccount.com")
    settings.GOOGLE_SERVICE_ACCOUNT_KEY = json.dumps(
        {"type": "service_account", "client_email": spreadsheet.service_account_email}
    )
    settings.GOOGLE_SHEETS_SPREADSHEET_ID = SPREADSHEET_ID

    def connect(info: dict[str, str], scopes: Sequence[str]) -> FakeClient:
        spreadsheet.connected_as = info["client_email"]
        spreadsheet.scopes = list(scopes)
        return FakeClient(spreadsheet)

    monkeypatch.setattr(gspread, "service_account_from_dict", connect)
    return spreadsheet
