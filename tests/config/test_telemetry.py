import io
import json
import logging
import re
from collections import Counter
from typing import TYPE_CHECKING
from unittest.mock import Mock
from wsgiref.util import setup_testing_defaults

import pytest
import sentry_sdk
from celery.signals import task_failure
from django.conf import settings
from django.core.handlers.wsgi import WSGIHandler
from django.db import DataError, connection, transaction
from django.forms.models import model_to_dict
from django.urls import reverse
from opentelemetry import trace
from opentelemetry.instrumentation.celery import CeleryInstrumentor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import Histogram, HistogramDataPoint, InMemoryMetricReader
from opentelemetry.sdk.trace import TracerProvider
from structlog import get_logger
from structlog.testing import capture_logs

from config.celery import task_log_receiver
from config.telemetry import (
    TASK_RUNTIME_VIEW,
    add_trace_ids,
    redact_logged_urls,
    start_error_reporting,
)
from notifications.tasks import resend_unsent_confirmation_mails, send_confirmation_mail

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from django.test import Client
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
    from sentry_sdk.envelope import Envelope
    from sentry_sdk.types import Event

    from applications.models import Application
    from courses.models import Course

SEARCH_TERM = "9876-5432"
SEARCH_URL = f"{reverse('applications:api-admin-list')}?status=RECEIVED&search={SEARCH_TERM}"
ADMIN_SEARCH_URL = (
    f"{reverse('admin:applications_application_changelist')}?q={SEARCH_TERM}&status__exact=RECEIVED"
)
UNROUTED_SEARCH_URL = SEARCH_URL.replace("/?", "?", 1)
COURSE_SEARCH_URL = f"{reverse('courses:list')}?search={SEARCH_TERM}"
CREATE_URL = reverse("applications:api-create")
SENTRY_TEST_DSN = "https://public@sentry.invalid/1"
CLIENT_ADDRESS = "203.0.113.7"
PERSONAL_FIELDS = ("name", "phone", "email", "postal_code", "address", "address_detail")
REJECTED_ROW_MESSAGE = (
    'new row for relation "applications_application" '
    'violates check constraint "rejects_every_row" (SQLSTATE 23514)'
)
APPLICANT_NAME = "홍길동"
APPLICANT_EMAIL = "hong@example.com"
APPLICANT_PHONE = "010-1234-5678"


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


def wsgi_request(method: str, url: str, *, body: bytes = b"", cookie: str = "") -> str:
    path, _, query = url.partition("?")
    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "QUERY_STRING": query,
        "HTTP_HOST": "testserver",
        "HTTP_COOKIE": cookie,
        "HTTP_X_FORWARDED_FOR": CLIENT_ADDRESS,
        "CONTENT_TYPE": "application/json",
        "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": io.BytesIO(body),
    }
    setup_testing_defaults(environ)
    start_response = Mock()
    list(WSGIHandler()(environ, start_response))
    return str(start_response.call_args.args[0])


def personal_values_in(text: str, applicant: dict[str, object]) -> list[object]:
    return [
        applicant[field]
        for field in PERSONAL_FIELDS
        if applicant[field] and re.search(rf"\b{re.escape(str(applicant[field]))}\b", text)
    ]


def logged_exception_types(output: str) -> set[tuple[str, ...]]:
    logs = [json.loads(line) for line in output.splitlines()]
    return {
        tuple(stack["exc_type"] for stack in log["exception"]) for log in logs if "exception" in log
    }


def logged_exception_messages(output: str) -> set[str]:
    logs = [json.loads(line) for line in output.splitlines()]
    return {stack["exc_value"] for log in logs for stack in log.get("exception", [])}


def fail_with(message: str) -> None:
    raise RuntimeError(message)


@pytest.fixture
def sentry_events(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[Event]]:
    start_error_reporting(SENTRY_TEST_DSN, environment="test")
    client = sentry_sdk.get_client()
    events: list[Event] = []

    def capture(envelope: Envelope) -> None:
        if event := envelope.get_event():
            events.append(event)

    monkeypatch.setattr(client.transport, "capture_envelope", capture)
    yield events
    client.close()
    sentry_sdk.get_global_scope().set_client(None)


@pytest.fixture
def applications_rejected_by_database() -> None:
    with connection.cursor() as cursor:
        cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
        cursor.execute(
            "ALTER TABLE applications_application "
            "ADD CONSTRAINT rejects_every_row CHECK (false) NOT VALID"
        )


@pytest.fixture
def applications_table_unavailable() -> None:
    with connection.cursor() as cursor:
        cursor.execute("ALTER TABLE applications_application RENAME TO applications_unavailable")


@pytest.fixture
def log_output() -> Iterator[io.StringIO]:
    handler = logging.getHandlerByName("stdout")
    assert isinstance(handler, logging.StreamHandler)
    output = io.StringIO()
    previous = handler.setStream(output)
    yield output
    handler.setStream(previous)


@pytest.fixture
def worker_task_failure_log() -> Iterator[None]:
    task_failure.connect(task_log_receiver.receiver_task_failure)
    yield
    task_failure.disconnect(task_log_receiver.receiver_task_failure)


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
    assert {log["search_length"] for log in logs if "request" in log} == {len(SEARCH_TERM)}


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


def test_error_reporting_stays_off_without_dsn() -> None:
    start_error_reporting("", environment="test")

    assert not sentry_sdk.is_initialized()


@pytest.mark.django_db
@pytest.mark.usefixtures("kept_db_connection", "applications_rejected_by_database")
def test_error_event_of_failed_application_carries_no_personal_data(
    course: Course,
    application_payload: Callable[..., dict[str, object]],
    sentry_events: list[Event],
) -> None:
    payload = application_payload(course)

    status = wsgi_request("POST", CREATE_URL, body=json.dumps(payload).encode())

    assert status == "500 Internal Server Error"
    [event] = sentry_events
    assert [each["type"] for each in event["exception"]["values"]] == [
        "CheckViolation",
        "IntegrityError",
    ]
    assert event["tags"] == {"sqlstate": "23514", "db_constraint": "rejects_every_row"}
    assert personal_values_in(json.dumps(event, ensure_ascii=False), payload) == []
    assert CLIENT_ADDRESS not in json.dumps(event)


@pytest.mark.django_db
@pytest.mark.usefixtures("kept_db_connection", "applications_table_unavailable")
def test_error_event_hides_search_term_but_keeps_other_query(
    staff_client: Client, sentry_events: list[Event]
) -> None:
    session_id = staff_client.cookies[settings.SESSION_COOKIE_NAME].value

    status = wsgi_request("GET", SEARCH_URL, cookie=f"{settings.SESSION_COOKIE_NAME}={session_id}")

    assert status == "500 Internal Server Error"
    [event] = sentry_events
    assert SEARCH_TERM not in json.dumps(event)
    assert event["request"]["query_string"] == "status=RECEIVED&search=%5BFiltered%5D"


@pytest.mark.django_db
@pytest.mark.usefixtures("kept_db_connection", "applications_rejected_by_database")
def test_error_log_of_failed_application_keeps_constraint_and_sqlstate_but_no_personal_data(
    course: Course,
    application_payload: Callable[..., dict[str, object]],
    log_output: io.StringIO,
) -> None:
    payload = application_payload(course)

    status = wsgi_request("POST", CREATE_URL, body=json.dumps(payload).encode())

    assert status == "500 Internal Server Error"
    logged = log_output.getvalue()
    assert logged_exception_types(logged) == {("IntegrityError", "CheckViolation")}
    assert logged_exception_messages(logged) == {REJECTED_ROW_MESSAGE}
    assert personal_values_in(logged, payload) == []


@pytest.mark.django_db
@pytest.mark.usefixtures("application", "applications_rejected_by_database")
@pytest.mark.usefixtures("worker_task_failure_log")
def test_error_log_of_failed_task_keeps_constraint_and_sqlstate_but_no_personal_data(
    application: Application, log_output: io.StringIO
) -> None:
    send_confirmation_mail.delay(application.pk)

    logged = log_output.getvalue()
    assert logged_exception_types(logged) == {("IntegrityError", "CheckViolation")}
    assert logged_exception_messages(logged) == {REJECTED_ROW_MESSAGE}
    assert any(
        json.loads(line)["event"].endswith(f"IntegrityError({REJECTED_ROW_MESSAGE!r})")
        for line in logged.splitlines()
    )
    assert personal_values_in(logged, model_to_dict(application)) == []


@pytest.mark.django_db
def test_error_log_hides_input_value_that_database_could_not_convert(
    log_output: io.StringIO,
) -> None:
    try:
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute("SELECT %s::integer", [APPLICANT_NAME])
    except DataError:
        get_logger().exception("conversion_failed")

    logged = log_output.getvalue()
    assert logged_exception_messages(logged) == {"[FILTERED] (SQLSTATE 22P02)"}
    assert APPLICANT_NAME not in logged


def test_error_log_keeps_message_of_other_exception_but_hides_email_and_phone(
    log_output: io.StringIO,
) -> None:
    try:
        fail_with(f"mail queue is full for {APPLICANT_EMAIL} / {APPLICANT_PHONE}")
    except RuntimeError:
        get_logger().exception("queue_failed")

    assert logged_exception_messages(log_output.getvalue()) == {
        "mail queue is full for [FILTERED] / [FILTERED]"
    }


@pytest.mark.django_db
@pytest.mark.usefixtures("kept_db_connection", "applications_rejected_by_database")
def test_error_span_of_failed_application_keeps_exception_type_but_no_personal_data(
    course: Course,
    application_payload: Callable[..., dict[str, object]],
    exported_spans: InMemorySpanExporter,
) -> None:
    payload = application_payload(course)

    status = wsgi_request("POST", CREATE_URL, body=json.dumps(payload).encode())

    assert status == "500 Internal Server Error"
    [span] = exported_spans.get_finished_spans()
    [event] = span.events
    assert (event.attributes or {})["exception.type"] == "django.db.utils.IntegrityError"
    assert personal_values_in(span.to_json(), payload) == []
