import os
import re
from typing import TYPE_CHECKING

from django.urls import Resolver404, resolve
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.instrumentation.auto_instrumentation import initialize
from opentelemetry.instrumentation.celery import CeleryInstrumentor
from opentelemetry.instrumentation.django import DjangoInstrumentor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.metrics.view import ExplicitBucketHistogramAggregation, View
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan

if TYPE_CHECKING:
    from django.http import HttpRequest
    from structlog.typing import EventDict, WrappedLogger

SEARCH_VALUE = re.compile(r"(?:(?<=[?&]search=)|(?<=[?&]q=))[^&#\s\"]*")
LOGGED_URL_KEYS = ("event", "request")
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


def redact_search(text: str) -> str:
    return SEARCH_VALUE.sub("[FILTERED]", text)


def start_telemetry(service_name: str) -> None:
    if "OTEL_EXPORTER_OTLP_ENDPOINT" not in os.environ:
        return
    os.environ.setdefault("OTEL_SERVICE_NAME", service_name)
    os.environ["OTEL_PYTHON_DISABLED_INSTRUMENTATIONS"] = "django,celery"
    initialize()
    DjangoInstrumentor().instrument(request_hook=hide_search_and_unrouted_address)
    CeleryInstrumentor().instrument(
        meter_provider=MeterProvider(
            resource=Resource.create(),
            metric_readers=[PeriodicExportingMetricReader(OTLPMetricExporter())],
            views=[TASK_RUNTIME_VIEW],
        )
    )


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
        if isinstance(value, str):
            event_dict[key] = redact_search(value)
    return event_dict
