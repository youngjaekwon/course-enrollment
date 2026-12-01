from typing import TYPE_CHECKING

import pytest
from django.urls import reverse
from opentelemetry import trace
from opentelemetry.instrumentation.django import DjangoInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from structlog import get_logger
from structlog.testing import capture_logs

from config.telemetry import add_trace_ids, redact_logged_urls, redact_search_in_span

if TYPE_CHECKING:
    from collections.abc import Iterator

    from django.test import Client

SEARCH_TERM = "9876-5432"
SEARCH_URL = f"{reverse('applications:api-admin-list')}?status=RECEIVED&search={SEARCH_TERM}"
ADMIN_SEARCH_URL = (
    f"{reverse('admin:applications_application_changelist')}?q={SEARCH_TERM}&status__exact=RECEIVED"
)


@pytest.fixture
def exported_spans() -> Iterator[InMemorySpanExporter]:
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    DjangoInstrumentor().instrument(tracer_provider=provider, request_hook=redact_search_in_span)
    yield exporter
    DjangoInstrumentor().uninstrument()


def test_logs_inside_a_span_carry_its_trace_and_span_ids() -> None:
    tracer = TracerProvider().get_tracer(__name__)

    with capture_logs(processors=[add_trace_ids]) as logs:
        get_logger().info("outside")
        with tracer.start_as_current_span("request") as span:
            get_logger().info("inside")

    context = span.get_span_context()
    assert "trace_id" not in logs[0]
    assert (logs[1]["trace_id"], logs[1]["span_id"]) == (
        trace.format_trace_id(context.trace_id),
        trace.format_span_id(context.span_id),
    )


@pytest.mark.django_db
def test_request_logs_hide_search_term_but_keep_other_query(staff_client: Client) -> None:
    with capture_logs(processors=[redact_logged_urls]) as logs:
        staff_client.get(SEARCH_URL)

    logged_requests = [log["request"] for log in logs if "request" in log]
    assert logged_requests
    assert all(SEARCH_TERM not in request for request in logged_requests)
    assert all("status=RECEIVED&search=[FILTERED]" in request for request in logged_requests)


@pytest.mark.parametrize("url", [SEARCH_URL, ADMIN_SEARCH_URL], ids=["api", "admin"])
def test_server_access_log_line_hides_search_term(url: str) -> None:
    access_line = f'"GET {url} HTTP/1.1" 200 52'

    with capture_logs(processors=[redact_logged_urls]) as logs:
        get_logger().info(access_line)

    assert logs[0]["event"] == access_line.replace(SEARCH_TERM, "[FILTERED]")


@pytest.mark.django_db
@pytest.mark.parametrize(
    "raw_uri",
    ["", SEARCH_URL],
    ids=["runserver", "gunicorn"],
)
def test_request_span_hides_search_term_but_keeps_path(
    staff_client: Client,
    exported_spans: InMemorySpanExporter,
    raw_uri: str,
) -> None:
    staff_client.get(SEARCH_URL, RAW_URI=raw_uri)

    [span] = exported_spans.get_finished_spans()
    url_values = [str(value) for value in (span.attributes or {}).values()]
    assert all(SEARCH_TERM not in value for value in url_values)
    assert any("search=[FILTERED]" in value for value in url_values)
