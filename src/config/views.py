from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from applications.views import ApplicationListPageView
from exports.views import ExportListPageView

SAMPLE_ROW_COUNT = 480
SAMPLE_PAGE_SIZE = 20
SAMPLE_PAGE = "7"
SAMPLE_OPTIONS = [("", "전체 분야"), ("programming", "프로그래밍"), ("data", "데이터")]
MANAGE_PAGES = (
    ("applications:manage-list", ApplicationListPageView),
    ("exports:manage-list", ExportListPageView),
)


def component_catalog(request: HttpRequest, layout: str) -> HttpResponse:
    if not settings.DEBUG:
        raise Http404
    rows = Paginator(range(SAMPLE_ROW_COUNT), SAMPLE_PAGE_SIZE)
    context = {
        "page": rows.get_page(request.GET.get("page", SAMPLE_PAGE)),
        "options": SAMPLE_OPTIONS,
    }
    return render(request, f"catalog/{layout}.html", context)


@login_required
def first_manage_page(request: HttpRequest) -> HttpResponse:
    for url_name, page in MANAGE_PAGES:
        if request.user.is_staff and request.user.has_perms(page.permission_required):
            return redirect(url_name)
    raise PermissionDenied
