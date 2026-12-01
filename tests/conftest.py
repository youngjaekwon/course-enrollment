import datetime as dt
from typing import TYPE_CHECKING

import pytest
from django.core.cache import cache
from django.utils import timezone
from opentelemetry import metrics
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader, Sum

from applications.models import Application
from courses.models import Course

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.contrib.auth.models import User
    from django.test import Client


@pytest.fixture(autouse=True)
def empty_cache() -> None:
    cache.clear()


@pytest.fixture(scope="session")
def metric_reader() -> InMemoryMetricReader:
    reader = InMemoryMetricReader()
    metrics.set_meter_provider(MeterProvider(metric_readers=[reader]))
    return reader


@pytest.fixture
def counter_total(metric_reader: InMemoryMetricReader) -> Callable[..., int]:
    def total(name: str, **attributes: str) -> int:
        data = metric_reader.get_metrics_data()
        if data is None:
            return 0
        return sum(
            int(point.value)
            for resource_metrics in data.resource_metrics
            for scope_metrics in resource_metrics.scope_metrics
            for metric in scope_metrics.metrics
            if metric.name == name and isinstance(metric.data, Sum)
            for point in metric.data.data_points
            if point.attributes == attributes
        )

    return total


@pytest.fixture
def make_course() -> Callable[..., Course]:
    def make(title: str, *, is_active: bool = True, curriculum: tuple[str, ...] = ()) -> Course:
        course = Course.objects.create(
            title=title, summary=f"{title} 요약", description=f"{title} 설명", is_active=is_active
        )
        for order, item_title in enumerate(curriculum, start=1):
            course.curriculum_items.create(order=order, title=item_title)
        return course

    return make


@pytest.fixture
def course(make_course: Callable[..., Course]) -> Course:
    return make_course("파이썬 입문")


@pytest.fixture
def make_application() -> Callable[..., Application]:
    def make(course: Course, email: str, **fields: object) -> Application:
        defaults: dict[str, object] = {
            "name": "홍길동",
            "phone": "010-1234-5678",
            "postal_code": "06236",
            "address": "서울특별시 강남구 테헤란로 152",
            "contact_date": dt.date(2026, 12, 15),
            "agreed_at": timezone.now(),
        }
        return Application.objects.create(course=course, email=email, **(defaults | fields))

    return make


@pytest.fixture
def application(course: Course, make_application: Callable[..., Application]) -> Application:
    return make_application(course, "hong@example.com")


@pytest.fixture
def application_payload() -> Callable[..., dict[str, object]]:
    def build(course: Course, **overrides: object) -> dict[str, object]:
        return {
            "course": course.slug,
            "name": "홍길동",
            "phone": "010-1234-5678",
            "email": "hong@example.com",
            "postal_code": "06236",
            "address": "서울특별시 강남구 테헤란로 152",
            "address_detail": "5층",
            "contact_date": timezone.localdate().isoformat(),
            "privacy_agreed": True,
            **overrides,
        }

    return build


@pytest.fixture
def staff_user(django_user_model: type[User]) -> User:
    return django_user_model.objects.create_user("staff", is_staff=True)


@pytest.fixture
def staff_client(client: Client, staff_user: User) -> Client:
    client.force_login(staff_user)
    return client
