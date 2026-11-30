import os
from typing import TYPE_CHECKING

from opentelemetry import trace
from opentelemetry.instrumentation.auto_instrumentation import initialize

if TYPE_CHECKING:
    from structlog.typing import EventDict, WrappedLogger


def start_telemetry(service_name: str) -> None:
    if "OTEL_EXPORTER_OTLP_ENDPOINT" not in os.environ:
        return
    os.environ.setdefault("OTEL_SERVICE_NAME", service_name)
    initialize()


def add_trace_ids(_: WrappedLogger, __: str, event_dict: EventDict) -> EventDict:
    span_context = trace.get_current_span().get_span_context()
    if span_context.is_valid:
        event_dict["trace_id"] = trace.format_trace_id(span_context.trace_id)
        event_dict["span_id"] = trace.format_span_id(span_context.span_id)
    return event_dict
