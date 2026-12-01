from typing import Any, override

from common.views import ManagePageView
from exports.models import SheetsExportStatus


class ExportListPageView(ManagePageView):
    template_name = "exports/list.html"
    permission_required = ("exports.view_sheetsexport",)

    @override
    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        return super().get_context_data(
            **kwargs,
            status_labels=dict(SheetsExportStatus.choices),
        )
