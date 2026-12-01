from django.conf import settings
from django.core.paginator import Paginator
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render

SAMPLE_ROW_COUNT = 480
SAMPLE_PAGE_SIZE = 20
SAMPLE_PAGE = "7"
SAMPLE_OPTIONS = [("", "전체 분야"), ("programming", "프로그래밍"), ("data", "데이터")]


def component_catalog(request: HttpRequest, layout: str) -> HttpResponse:
    if not settings.DEBUG:
        raise Http404
    rows = Paginator(range(SAMPLE_ROW_COUNT), SAMPLE_PAGE_SIZE)
    context = {
        "page": rows.get_page(request.GET.get("page", SAMPLE_PAGE)),
        "options": SAMPLE_OPTIONS,
    }
    return render(request, f"catalog/{layout}.html", context)
