from typing import TYPE_CHECKING

from django.conf import settings
from django.contrib.staticfiles.storage import ManifestFilesMixin, staticfiles_storage
from django.template import Library
from django.utils import timezone
from django.utils.html import format_html, format_html_join

if TYPE_CHECKING:
    import datetime as dt

    from django.core.paginator import Page
    from django.utils.safestring import SafeString

register = Library()

SHARED_MODULE_DIR = "js/"
WEEKDAYS = "월화수목금토일"


@register.simple_tag
def importmap() -> SafeString | str:
    if not isinstance(staticfiles_storage, ManifestFilesMixin):
        return ""
    shared_modules = sorted(
        name
        for name in staticfiles_storage.hashed_files
        if name.startswith(SHARED_MODULE_DIR) and name.endswith(".js")
    )
    entries = format_html_join(
        ",",
        '"{}":"{}"',
        (
            (f"{settings.STATIC_URL}{name}", staticfiles_storage.url(name))
            for name in shared_modules
        ),
    )
    return format_html('<script type="importmap">{{"imports":{{{}}}}}</script>', entries)


@register.filter
def elided_pages(page: Page[object]) -> list[int | str]:
    return list(page.paginator.get_elided_page_range(page.number))


def korean_month_day(value: dt.date) -> str:
    return f"{value.month}월 {value.day}일({WEEKDAYS[value.weekday()]})"


@register.filter
def korean_date(value: dt.date) -> str:
    return f"{value.year}년 {korean_month_day(value)}"


@register.filter
def korean_short_date(value: dt.date) -> str:
    if value.year == timezone.localdate().year:
        return korean_month_day(value)
    return korean_date(value)


@register.filter
def korean_period(start: dt.date, end: dt.date) -> str:
    end_text = korean_month_day(end) if end.year == start.year else korean_date(end)
    return f"{korean_short_date(start)} ~ {end_text}"


@register.filter
def korean_datetime(value: dt.datetime) -> str:
    local = timezone.localtime(value)
    return f"{korean_date(local)} {local:%H:%M}"
