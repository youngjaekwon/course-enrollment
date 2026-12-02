from typing import TYPE_CHECKING

import pytest
from django.core.signals import request_started
from django.db import close_old_connections
from opentelemetry.instrumentation.django import DjangoInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from config.telemetry import SpanExporterWithoutExceptionMessages, hide_search_and_unrouted_address

if TYPE_CHECKING:
    from collections.abc import Iterator


@pytest.fixture
def exported_spans() -> Iterator[InMemorySpanExporter]:
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(SpanExporterWithoutExceptionMessages(exporter)))
    DjangoInstrumentor().instrument(
        tracer_provider=provider, request_hook=hide_search_and_unrouted_address
    )
    yield exporter
    DjangoInstrumentor().uninstrument()


@pytest.fixture
def kept_db_connection() -> Iterator[None]:
    request_started.disconnect(close_old_connections)
    yield
    request_started.connect(close_old_connections)
