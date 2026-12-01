from common.views import ManagePageView


class ApplicationListPageView(ManagePageView):
    template_name = "applications/list.html"
    permission_required = ("applications.view_application",)
