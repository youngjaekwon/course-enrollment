from typing import TYPE_CHECKING

import pytest
from django.urls import reverse

from exports.models import SheetsExport, SheetsExportStatus

if TYPE_CHECKING:
    from django.test import Client

CHANGELIST_URL = reverse("admin:exports_sheetsexport_changelist")
WORKSHEET_URL = "https://docs.google.com/spreadsheets/d/spreadsheet-id/edit#gid=1"


@pytest.mark.django_db
def test_admin_lists_exports_with_sheet_link_and_failure_reason(admin_client: Client) -> None:
    SheetsExport.objects.create(
        application_count=3,
        status=SheetsExportStatus.SUCCEEDED,
        worksheet_title="신청 2026-11-30 21:00:00",
        worksheet_url=WORKSHEET_URL,
    )
    SheetsExport.objects.create(
        application_count=1, status=SheetsExportStatus.FAILED, error="편집자로 공유하세요."
    )

    page = admin_client.get(CHANGELIST_URL).content.decode()

    link = f'<a href="{WORKSHEET_URL}" target="_blank" rel="noopener">신청 2026-11-30 21:00:00</a>'
    assert link in page
    assert "편집자로 공유하세요." in page


@pytest.mark.django_db
def test_exports_cannot_be_added_or_changed_in_admin(admin_client: Client) -> None:
    export = SheetsExport.objects.create(application_count=0)

    add = admin_client.get(reverse("admin:exports_sheetsexport_add"))
    change = admin_client.post(
        reverse("admin:exports_sheetsexport_change", args=[export.pk]),
        {"status": SheetsExportStatus.SUCCEEDED},
    )

    assert (add.status_code, change.status_code) == (403, 403)
    export.refresh_from_db()
    assert export.status == SheetsExportStatus.QUEUED
