from typing import TYPE_CHECKING

from django.conf import settings
from django.contrib.staticfiles.storage import ManifestFilesMixin, staticfiles_storage
from django.template import Library
from django.utils.html import format_html, format_html_join

if TYPE_CHECKING:
    from django.core.paginator import Page
    from django.utils.safestring import SafeString

register = Library()

SHARED_MODULE_DIR = "js/"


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
