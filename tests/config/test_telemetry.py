from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from structlog import get_logger
from structlog.testing import capture_logs

from config.telemetry import add_trace_ids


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
