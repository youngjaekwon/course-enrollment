from collections import Counter
from typing import TYPE_CHECKING

import pytest
from django.urls import reverse
from opentelemetry import trace
from opentelemetry.instrumentation.celery import CeleryInstrumentor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import Histogram, HistogramDataPoint, InMemoryMetricReader
from opentelemetry.sdk.trace import TracerProvider
from structlog import get_logger
from structlog.testing import capture_logs

from config.telemetry import TASK_RUNTIME_VIEW, add_trace_ids, redact_logged_urls
from notifications.tasks import resend_unsent_confirmation_mails

if TYPE_CHECKING:
    from collections.abc import Iterator

    from django.test import Client
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

SEARCH_TERM = "9876-5432"
SEARCH_URL = f"{reverse('applications:api-admin-list')}?status=RECEIVED&search={SEARCH_TERM}"
ADMIN_SEARCH_URL = (
    f"{reverse('admin:applications_application_changelist')}?q={SEARCH_TERM}&status__exact=RECEIVED"
)
UNROUTED_SEARCH_URL = SEARCH_URL.replace("/?", "?", 1)
COURSE_SEARCH_URL = f"{reverse('courses:list')}?search={SEARCH_TERM}"


def request_counts_by_metric_target(metric_reader: InMemoryMetricReader) -> Counter[object]:
    counts: Counter[object] = Counter()
    data = metric_reader.get_metrics_data()
    for resource_metrics in data.resource_metrics if data else []:
        for scope_metrics in resource_metrics.scope_metrics:
            for metric in scope_metrics.metrics:
                if metric.name == "http.server.duration" and isinstance(metric.data, Histogram):
                    for point in metric.data.data_points:
                        counts[(point.attributes or {}).get("http.target")] += point.count
    return counts


def task_runtime_points(metric_reader: InMemoryMetricReader) -> list[HistogramDataPoint]:
    data = metric_reader.get_metrics_data()
    return [
        point
        for resource_metrics in (data.resource_metrics if data else [])
        for scope_metrics in resource_metrics.scope_metrics
        for metric in scope_metrics.metrics
        if metric.name == "flower.task.runtime.seconds" and isinstance(metric.data, Histogram)
        for point in metric.data.data_points
    ]


@pytest.fixture
def task_metric_reader() -> Iterator[InMemoryMetricReader]:
    reader = InMemoryMetricReader()
    meter_provider = MeterProvider(metric_readers=[reader], views=[TASK_RUNTIME_VIEW])
    CeleryInstrumentor().instrument(meter_provider=meter_provider)
    yield reader
    CeleryInstrumentor().uninstrument()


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


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("url", "target"),
    [
        (SEARCH_URL, "api/admin/applications/"),
        (COURSE_SEARCH_URL, "/"),
        (UNROUTED_SEARCH_URL, None),
    ],
    ids=["routed", "empty-route", "unrouted"],
)
@pytest.mark.usefixtures("exported_spans")
def test_request_metric_is_labeled_with_route_instead_of_address(
    client: Client,
    metric_reader: InMemoryMetricReader,
    url: str,
    target: str | None,
) -> None:
    before = request_counts_by_metric_target(metric_reader)

    client.get(url, RAW_URI=url)

    assert request_counts_by_metric_target(metric_reader) - before == Counter({target: 1})


@pytest.mark.django_db
def test_fast_task_runtime_is_counted_in_a_bucket_below_one_second(
    task_metric_reader: InMemoryMetricReader,
) -> None:
    resend_unsent_confirmation_mails.delay()

    [point] = task_runtime_points(task_metric_reader)
    filled_bucket = next(index for index, count in enumerate(point.bucket_counts) if count)
    assert point.explicit_bounds[filled_bucket] < 1
