"""
WSGI config for config project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/
"""

import os
from typing import TYPE_CHECKING
from urllib.parse import quote

from django.core.wsgi import get_wsgi_application

from config.telemetry import start_telemetry

if TYPE_CHECKING:
    from collections.abc import Iterable
    from wsgiref.types import StartResponse, WSGIEnvironment

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")
start_telemetry("web")

django_application = get_wsgi_application()


def application(environ: WSGIEnvironment, start_response: StartResponse) -> Iterable[bytes]:
    path = quote(environ.get("PATH_INFO", ""), safe="/;=,", encoding="latin-1")
    query = environ.get("QUERY_STRING")
    environ.setdefault("RAW_URI", f"{path}?{query}" if query else path)
    return django_application(environ, start_response)
