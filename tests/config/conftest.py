from typing import TYPE_CHECKING

import pytest
from opentelemetry.instrumentation.django import DjangoInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from config.telemetry import hide_search_and_unrouted_address

if TYPE_CHECKING:
    from collections.abc import Iterator


@pytest.fixture
def exported_spans() -> Iterator[InMemorySpanExporter]:
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    DjangoInstrumentor().instrument(
        tracer_provider=provider, request_hook=hide_search_and_unrouted_address
    )
    yield exporter
    DjangoInstrumentor().uninstrument()
