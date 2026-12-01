import datetime as dt
import re
from typing import TYPE_CHECKING

import pytest
from django.core.management import call_command
from django.template import Context, Template
from django.utils import timezone

if TYPE_CHECKING:
    from pathlib import Path

    from pytest_django.fixtures import Settings

MANIFEST_STORAGE = "django.contrib.staticfiles.storage.ManifestStaticFilesStorage"
IMPORTMAP = Template("{% load frontend %}{% importmap %}")


def weekday(value: dt.date) -> str:
    return "월화수목금토일"[value.weekday()]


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


def test_short_date_leaves_out_only_current_year() -> None:
    this_year = timezone.localdate().year
    dates = {"this_year": dt.date(this_year, 12, 31), "next_year": dt.date(this_year + 1, 1, 4)}

    rendered = Template(
        "{% load frontend %}{{ this_year|korean_short_date }} / {{ next_year|korean_short_date }}"
    ).render(Context(dates))

    assert rendered == (
        f"12월 31일({weekday(dates['this_year'])}) / "
        f"{this_year + 1}년 1월 4일({weekday(dates['next_year'])})"
    )


@pytest.mark.parametrize(
    ("end_month", "end_day", "years_later", "end_text"),
    [(12, 30, 0, "12월 30일"), (1, 8, 1, "{year}년 1월 8일")],
)
def test_period_leaves_out_end_year_only_when_it_matches_start(
    end_month: int, end_day: int, years_later: int, end_text: str
) -> None:
    start_year = timezone.localdate().year + 1
    start = dt.date(start_year, 12, 28)
    end = dt.date(start_year + years_later, end_month, end_day)

    rendered = Template("{% load frontend %}{{ start|korean_period:end }}").render(
        Context({"start": start, "end": end})
    )

    expected_end = end_text.format(year=end.year)
    assert rendered == (
        f"{start_year}년 12월 28일({weekday(start)}) ~ {expected_end}({weekday(end)})"
    )
