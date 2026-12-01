import re
from typing import TYPE_CHECKING

import pytest
from django.urls import reverse

if TYPE_CHECKING:
    from django.test import Client


@pytest.mark.django_db
def test_export_list_page_waits_for_api_with_status_labels(staff_client: Client) -> None:
    page = staff_client.get(reverse("exports:manage-list")).content.decode()

    assert re.search(r'aria-label="내보내기 기록"\s+aria-busy="true"', page)
    assert (
        '<script id="export-status-labels" type="application/json">'
        '{"QUEUED": "\\ub300\\uae30", "SUCCEEDED": "\\uc644\\ub8cc", "FAILED": "\\uc2e4\\ud328"}'
        "</script>"
    ) in page
    assert '<template id="export-row">' in page
