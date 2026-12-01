from common.views import ManagePageView


class ExportListPageView(ManagePageView):
    template_name = "exports/list.html"
    permission_required = ("exports.view_sheetsexport",)
