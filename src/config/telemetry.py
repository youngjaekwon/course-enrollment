import os
import re
import sys
from typing import TYPE_CHECKING, cast, override
from urllib.parse import unquote_plus

import psycopg
import sentry_sdk
from django.db import Error as DjangoDatabaseError
from django.urls import Resolver404, resolve
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.auto_instrumentation import initialize
from opentelemetry.instrumentation.celery import CeleryInstrumentor
from opentelemetry.instrumentation.django import DjangoInstrumentor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.metrics.view import ExplicitBucketHistogramAggregation, View
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import Event as SpanEvent
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SpanExporter, SpanExportResult
from opentelemetry.trace import Status
from sentry_sdk.integrations.redis import RedisIntegration
from structlog.processors import ExceptionRenderer
from structlog.tracebacks import ExceptionDictTransformer

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Sequence

    from django.http import HttpRequest
    from sentry_sdk.types import Event, Hint
    from structlog.typing import EventDict, WrappedLogger

FILTERED = "[FILTERED]"
SEARCH_PARAMETERS = ["search", "q"]
CLIENT_ADDRESS_HEADERS = ["forwarded", "-ip", "remote-", "via", "-user"]
SEARCH_VALUE = re.compile(r"(?:(?<=[?&]search=)|(?<=[?&]q=))[^&#\s\"]*")
LOGGED_URL_KEYS = ("event", "request")
CONTACT_VALUE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+|\b01[016789][- ]?\d{3,4}[- ]?\d{4}\b")
DATA_EXCEPTION_SQLSTATE_CLASS = "22"
DURATION_METRIC_ATTRIBUTES = "opentelemetry-instrumentor-django.duration_attr_key"
METRIC_TARGET = "http.target"
TASK_RUNTIME_SECONDS = (
    0.005,
    0.01,
    0.025,
    0.05,
    0.075,
    0.1,
    0.25,
    0.5,
    0.75,
    1,
    2.5,
    5,
    7.5,
    10,
    30,
    60,
)
TASK_RUNTIME_VIEW = View(
    instrument_name="flower.task.runtime.seconds",
    aggregation=ExplicitBucketHistogramAggregation(TASK_RUNTIME_SECONDS),
)
EXCEPTION_RENDERER = ExceptionRenderer(ExceptionDictTransformer(show_locals=False))


def redact_search(text: str) -> str:
    return SEARCH_VALUE.sub(FILTERED, text)


def start_telemetry(service_name: str) -> None:
    if "OTEL_EXPORTER_OTLP_ENDPOINT" not in os.environ:
        return
    os.environ.setdefault("OTEL_SERVICE_NAME", service_name)
    os.environ["OTEL_PYTHON_DISABLED_INSTRUMENTATIONS"] = "django,celery"
    os.environ["OTEL_TRACES_EXPORTER"] = "none"
    initialize()
    cast("TracerProvider", trace.get_tracer_provider()).add_span_processor(
        BatchSpanProcessor(SpanExporterWithoutExceptionMessages(OTLPSpanExporter()))
    )
    DjangoInstrumentor().instrument(request_hook=hide_search_and_unrouted_address)
    CeleryInstrumentor().instrument(
        meter_provider=MeterProvider(
            resource=Resource.create(),
            metric_readers=[PeriodicExportingMetricReader(OTLPMetricExporter())],
            views=[TASK_RUNTIME_VIEW],
        )
    )


def start_error_reporting(dsn: str, environment: str) -> None:
    if not dsn:
        return
    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        data_collection={
            "user_info": False,
            "http_bodies": [],
            "http_headers": {"request": {"mode": "denylist", "terms": CLIENT_ADDRESS_HEADERS}},
            "url_query_params": {"mode": "denylist", "terms": SEARCH_PARAMETERS},
            "database_query_data": False,
            "stack_frame_variables": False,
        },
        disabled_integrations=[RedisIntegration()],
        before_send=hide_exception_messages,
    )


def hide_exception_messages(event: Event, hint: Hint) -> Event:
    for exception in event.get("exception", {}).get("values", []):
        exception["value"] = FILTERED
    raised = logged_exception(hint.get("exc_info"))
    for error in server_reported_database_errors(raised):
        event.setdefault("tags", {}).update(database_error_tags(error))
    return event


def database_error_tags(error: psycopg.Error) -> dict[str, str]:
    tags = {"sqlstate": error.sqlstate, "db_constraint": error.diag.constraint_name}
    return {name: value for name, value in tags.items() if value}


def hide_search_and_unrouted_address(span: trace.Span, request: HttpRequest) -> None:
    redact_search_in_span(span)
    label_metrics_with_route(request)


def label_metrics_with_route(request: HttpRequest) -> None:
    metric_attributes = request.META[DURATION_METRIC_ATTRIBUTES]
    try:
        metric_attributes[METRIC_TARGET] = resolve(request.path_info).route or "/"
    except Resolver404:
        metric_attributes.pop(METRIC_TARGET, None)


def redact_search_in_span(span: trace.Span) -> None:
    if not isinstance(span, ReadableSpan) or span.attributes is None:
        return
    span.set_attributes(
        {
            key: redact_search(value)
            for key, value in span.attributes.items()
            if isinstance(value, str) and SEARCH_VALUE.search(value)
        }
    )


def add_trace_ids(_: WrappedLogger, __: str, event_dict: EventDict) -> EventDict:
    span_context = trace.get_current_span().get_span_context()
    if span_context.is_valid:
        event_dict["trace_id"] = trace.format_trace_id(span_context.trace_id)
        event_dict["span_id"] = trace.format_span_id(span_context.span_id)
    return event_dict


def redact_logged_urls(_: WrappedLogger, __: str, event_dict: EventDict) -> EventDict:
    for key in LOGGED_URL_KEYS:
        value = event_dict.get(key)
        if isinstance(value, str) and (search := SEARCH_VALUE.search(value)):
            event_dict["search_length"] = len(unquote_plus(search.group()))
            event_dict[key] = redact_search(value)
    return event_dict


def hide_database_values_in_log(
    logger: WrappedLogger, method_name: str, event_dict: EventDict
) -> EventDict:
    exception = logged_exception(event_dict.get("exc_info"))
    event_dict = EXCEPTION_RENDERER(logger, method_name, event_dict)
    if exception is None:
        return event_dict
    database_errors = [
        error
        for error in exception_chain(exception)
        if isinstance(error, (psycopg.Error, DjangoDatabaseError)) and str(error)
    ]

    def without_database_and_contact_values(text: str) -> str:
        for error in database_errors:
            summary = database_error_summary(error)
            text = text.replace(repr(error), f"{type(error).__name__}({summary!r})")
            text = text.replace(str(error), summary)
        return CONTACT_VALUE.sub(FILTERED, text)

    return cast("EventDict", with_strings_changed(event_dict, without_database_and_contact_values))


def logged_exception(exc_info: object) -> BaseException | None:
    if isinstance(exc_info, BaseException):
        return exc_info
    if isinstance(exc_info, tuple):
        return cast("BaseException | None", exc_info[1])
    return sys.exc_info()[1] if exc_info else None


def exception_chain(exception: BaseException | None) -> Iterator[BaseException]:
    pending = [exception]
    seen: set[int] = set()
    while pending:
        current = pending.pop()
        if current is None or id(current) in seen:
            continue
        seen.add(id(current))
        yield current
        pending += [current.__cause__, current.__context__, *getattr(current, "exceptions", ())]


def server_reported_database_errors(exception: BaseException | None) -> Iterator[psycopg.Error]:
    for error in exception_chain(exception):
        if isinstance(error, psycopg.Error) and error.sqlstate:
            yield error


def database_error_summary(error: BaseException) -> str:
    reported = next(server_reported_database_errors(error), None)
    if reported is None or reported.sqlstate is None:
        return str(error)
    carries_input_value = reported.sqlstate.startswith(DATA_EXCEPTION_SQLSTATE_CLASS)
    first_line = FILTERED if carries_input_value else reported.diag.message_primary
    return f"{first_line} (SQLSTATE {reported.sqlstate})"


def with_strings_changed(value: object, change: Callable[[str], str]) -> object:
    if isinstance(value, str):
        return change(value)
    if isinstance(value, list):
        return [with_strings_changed(item, change) for item in value]
    if isinstance(value, dict):
        return {key: with_strings_changed(item, change) for key, item in value.items()}
    return value


class SpanExporterWithoutExceptionMessages(SpanExporter):
    def __init__(self, exporter: SpanExporter) -> None:
        self.exporter = exporter

    @override
    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        return self.exporter.export([without_exception_messages(span) for span in spans])

    @override
    def shutdown(self) -> None:
        self.exporter.shutdown()

    @override
    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return self.exporter.force_flush(timeout_millis)


def without_exception_messages(span: ReadableSpan) -> ReadableSpan:
    description = FILTERED if span.status.description else None
    return ReadableSpan(
        name=span.name,
        context=span.context,
        parent=span.parent,
        resource=span.resource,
        attributes=span.attributes,
        events=[hide_exception_message(event) for event in span.events],
        links=span.links,
        kind=span.kind,
        status=Status(span.status.status_code, description),
        start_time=span.start_time,
        end_time=span.end_time,
        instrumentation_scope=span.instrumentation_scope,
    )


def hide_exception_message(event: SpanEvent) -> SpanEvent:
    if event.name != "exception":
        return event
    hidden = {"exception.message": FILTERED, "exception.stacktrace": FILTERED}
    return SpanEvent(event.name, {**(event.attributes or {}), **hidden}, event.timestamp)
