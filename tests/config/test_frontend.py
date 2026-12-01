import datetime as dt
import re
from typing import TYPE_CHECKING

from django.core.management import call_command
from django.template import Context, Template

if TYPE_CHECKING:
    from pathlib import Path

    from pytest_django.fixtures import Settings

MANIFEST_STORAGE = "django.contrib.staticfiles.storage.ManifestStaticFilesStorage"
IMPORTMAP = Template("{% load frontend %}{% importmap %}")


def test_importmap_is_empty_without_hashed_static_files() -> None:
    assert IMPORTMAP.render(Context()) == ""


def test_importmap_points_shared_modules_to_hashed_files(
    settings: Settings, tmp_path: Path
) -> None:
    settings.STATIC_ROOT = tmp_path
    settings.STORAGES = {**settings.STORAGES, "staticfiles": {"BACKEND": MANIFEST_STORAGE}}
    call_command("collectstatic", interactive=False, verbosity=0)

    rendered = IMPORTMAP.render(Context())

    assert rendered.startswith('<script type="importmap">{"imports":{')
    assert re.search(r'"/static/js/api\.js":"/static/js/api\.[0-9a-f]{12}\.js"', rendered)
    assert "catalog/" not in rendered
    assert "admin/" not in rendered


def test_korean_datetime_shows_seoul_date_with_weekday() -> None:
    utc_late_night = dt.datetime(2026, 11, 30, 23, 5, tzinfo=dt.UTC)

    rendered = Template("{% load frontend %}{{ value|korean_datetime }}").render(
        Context({"value": utc_late_night})
    )

    assert rendered == "2026년 12월 1일(화) 08:05"


def test_korean_month_day_leaves_out_year() -> None:
    rendered = Template("{% load frontend %}{{ value|korean_month_day }}").render(
        Context({"value": dt.date(2027, 1, 29)})
    )

    assert rendered == "1월 29일(금)"
