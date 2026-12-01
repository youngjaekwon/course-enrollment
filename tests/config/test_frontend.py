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
