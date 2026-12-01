from importlib import import_module
from typing import TYPE_CHECKING
from unittest.mock import Mock
from urllib.parse import unquote_to_bytes
from wsgiref.util import setup_testing_defaults

import pytest
from django.core.signals import request_started
from django.db import close_old_connections
from django.urls import reverse

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    from courses.models import Course


@pytest.fixture
def kept_db_connection() -> Iterator[None]:
    request_started.disconnect(close_old_connections)
    yield
    request_started.connect(close_old_connections)


@pytest.mark.django_db
@pytest.mark.usefixtures("kept_db_connection")
def test_korean_slug_course_page_opens_and_is_traced_when_server_omits_raw_uri(
    make_course: Callable[..., Course],
    exported_spans: InMemorySpanExporter,
) -> None:
    course_url = reverse("courses:detail", kwargs={"slug": make_course("파이썬 기초").slug})
    environ = {
        "PATH_INFO": unquote_to_bytes(course_url).decode("latin-1"),
        "HTTP_HOST": "testserver",
    }
    setup_testing_defaults(environ)
    start_response = Mock()

    import_module("config.wsgi").application(environ, start_response)

    assert start_response.call_args.args[0] == "200 OK"
    [span] = exported_spans.get_finished_spans()
    assert (span.attributes or {}).get("http.target") == course_url
