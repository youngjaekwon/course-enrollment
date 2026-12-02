import datetime as dt
from typing import TYPE_CHECKING

import pytest
from django.contrib.auth.models import Permission
from django.core.cache import cache
from django.utils import timezone
from opentelemetry import metrics
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader, NumberDataPoint

from applications.models import Application
from courses.models import Category, Course, CourseLevel, DeliveryMode, slugify_title

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from django.contrib.auth.models import User
    from django.test import Client
    from opentelemetry.sdk.metrics.export import DataPointT
    from pytest_django.fixtures import Settings


@pytest.fixture(autouse=True)
def empty_cache() -> None:
    cache.clear()


@pytest.fixture
def media_root(settings: Settings, tmp_path: Path) -> Path:
    settings.MEDIA_ROOT = tmp_path
    return tmp_path


@pytest.fixture(scope="session")
def metric_reader() -> InMemoryMetricReader:
    reader = InMemoryMetricReader()
    metrics.set_meter_provider(MeterProvider(metric_readers=[reader]))
    return reader


@pytest.fixture
def metric_points() -> Callable[[InMemoryMetricReader, str], list[DataPointT]]:
    def points(reader: InMemoryMetricReader, name: str) -> list[DataPointT]:
        data = reader.get_metrics_data()
        return [
            point
            for resource_metrics in (data.resource_metrics if data else [])
            for scope_metrics in resource_metrics.scope_metrics
            for metric in scope_metrics.metrics
            if metric.name == name
            for point in metric.data.data_points
        ]

    return points


@pytest.fixture
def counter_total(
    metric_reader: InMemoryMetricReader, metric_points: Callable[..., list[DataPointT]]
) -> Callable[..., int]:
    def total(name: str, **attributes: str) -> int:
        return sum(
            int(point.value)
            for point in metric_points(metric_reader, name)
            if isinstance(point, NumberDataPoint) and point.attributes == attributes
        )

    return total


@pytest.fixture
def make_category() -> Callable[[str], Category]:
    def make(name: str) -> Category:
        category, _ = Category.objects.get_or_create(
            name=name, defaults={"slug": slugify_title(name)}
        )
        return category

    return make


@pytest.fixture
def make_course(make_category: Callable[[str], Category]) -> Callable[..., Course]:
    def make(
        title: str,
        *,
        category: str | None = "프로그래밍",
        curriculum: tuple[str, ...] = (),
        **fields: object,
    ) -> Course:
        today = timezone.localdate()
        defaults: dict[str, object] = {
            "summary": f"{title} 요약",
            "description": f"{title} 설명",
            "category": make_category(category) if category else None,
            "level": CourseLevel.INTRODUCTORY,
            "delivery_mode": DeliveryMode.ONLINE,
            "recruitment_deadline": today + dt.timedelta(days=30),
            "start_date": today + dt.timedelta(days=31),
            "end_date": today + dt.timedelta(days=60),
        }
        course = Course.objects.create(title=title, **(defaults | fields))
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
    user = django_user_model.objects.create_user("staff", is_staff=True)
    user.user_permissions.set(
        Permission.objects.filter(content_type__app_label__in=("applications", "exports"))
    )
    return user


@pytest.fixture
def make_manager(django_user_model: type[User]) -> Callable[..., User]:
    def make(*codenames: str, is_staff: bool = True) -> User:
        user = django_user_model.objects.create_user("manager", is_staff=is_staff)
        user.user_permissions.set(Permission.objects.filter(codename__in=codenames))
        return user

    return make


@pytest.fixture
def staff_client(client: Client, staff_user: User) -> Client:
    client.force_login(staff_user)
    return client
