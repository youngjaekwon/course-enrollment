import datetime as dt
import io
from typing import TYPE_CHECKING
from unittest import mock

import pytest
from celery.signals import task_prerun
from django.core import mail
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db.models import Count, F
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from applications.models import Application, ApplicationStatus
from courses.models import Category, Course, CourseLevel, DeliveryMode
from notifications.tasks import resend_unsent_confirmation_mails, send_due_reminder_mails

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

    from celery import Task
    from django.test import Client
    from pytest_django.fixtures import DjangoCaptureOnCommitCallbacks, Settings

SMALL = {"courses": 12, "applications": 1000}
COURSE_PAGE_SIZE = 40


def create_dummy_data(**options: int) -> str:
    output = io.StringIO()
    call_command("create_dummy_data", stdout=output, **options)
    return output.getvalue()


def days_from_today(days: int) -> dt.date:
    return timezone.localdate() + dt.timedelta(days=days)


@pytest.fixture(autouse=True)
def media_root(settings: Settings, tmp_path: Path) -> None:
    settings.MEDIA_ROOT = tmp_path


@pytest.fixture
def started_tasks() -> Iterator[list[str]]:
    names: list[str] = []

    def record(*, task: Task[..., object], **_: object) -> None:
        names.append(task.name)

    task_prerun.connect(record, weak=False)
    yield names
    task_prerun.disconnect(record)


@pytest.mark.django_db
def test_creates_courses_for_every_case() -> None:
    today = timezone.localdate()

    create_dummy_data(applications=0)

    courses = Course.objects.all()
    curriculum_sizes = Course.objects.annotate(n=Count("curriculum_items")).values_list("n")
    assert Category.objects.count() > 1
    assert {course.level for course in courses} == set(CourseLevel.values)
    assert {course.delivery_mode for course in courses} == set(DeliveryMode.values)
    assert courses.filter(recruitment_deadline__gt=days_from_today(7)).exists()
    assert courses.filter(recruitment_deadline__range=(days_from_today(1), days_from_today(7)))
    assert courses.filter(recruitment_deadline__lt=today).exists()
    assert courses.filter(is_active=False).exists()
    assert all(course.image for course in courses)
    with Image.open(courses[0].image) as cover:
        assert len(cover.convert("L").getcolors() or []) > 1
    assert {size for (size,) in curriculum_sizes} >= {0, 20}


@pytest.mark.django_db
def test_creates_applications_for_every_case() -> None:
    today = timezone.localdate()

    create_dummy_data(**SMALL)

    applications = Application.objects.all()
    counts = set(Course.objects.annotate(n=Count("applications")).values_list("n", flat=True))
    submitted_dates = {timezone.localdate(each.created_at) for each in applications}
    assert {status for (status,) in applications.values_list("status")} == set(
        ApplicationStatus.values
    )
    assert 0 in counts
    assert any(1 <= count < 10 for count in counts)
    assert max(counts) >= 200
    assert {days_from_today(-days) for days in range(8)} <= submitted_dates
    assert min(submitted_dates) <= today - dt.timedelta(days=60)
    assert not applications.filter(created_at__date__gt=F("course__recruitment_deadline"))
    assert applications.filter(admin_memo="").exists()
    assert applications.filter(admin_memo__contains="\n").exists()
    assert any(len(each.name) == 50 and " " not in each.name for each in applications)
    assert all(each.email.endswith("@example.com") for each in applications)


@pytest.mark.django_db
def test_draws_and_reports_counts_within_ten_percent_of_the_requested_ones() -> None:
    output = create_dummy_data(**SMALL)

    courses, applications = Course.objects.count(), Application.objects.count()
    assert abs(courses - SMALL["courses"]) <= SMALL["courses"] * 0.1
    assert abs(applications - SMALL["applications"]) <= SMALL["applications"] * 0.1
    assert f"교육 {courses}개, 신청 {applications}건" in output


@pytest.mark.django_db
def test_queues_no_mail_now_or_on_any_contact_date(
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks, started_tasks: list[str]
) -> None:
    with django_capture_on_commit_callbacks(execute=True):
        create_dummy_data(**SMALL)

    resend_unsent_confirmation_mails()
    for days in range(15):
        with mock.patch.object(timezone, "localdate", return_value=days_from_today(days)):
            send_due_reminder_mails()
    assert started_tasks == []
    assert mail.outbox == []


@pytest.mark.django_db
def test_created_courses_replace_a_cached_empty_course_list(
    client: Client, django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks
) -> None:
    client.get(reverse("courses:api-list"))

    with django_capture_on_commit_callbacks(execute=True):
        create_dummy_data(**SMALL)

    assert client.get(reverse("courses:api-list")).json()["count"] > 0


@pytest.mark.django_db
def test_default_course_count_fills_more_than_three_pages_of_open_courses(
    client: Client,
) -> None:
    create_dummy_data(applications=0)

    response = client.get(reverse("courses:api-list"), {"page": 4, "page_size": COURSE_PAGE_SIZE})

    assert response.status_code == 200
    assert response.json()["results"]


@pytest.mark.django_db
def test_same_seed_creates_same_data() -> None:
    def snapshot() -> tuple[list[tuple[object, ...]], list[tuple[object, ...]]]:
        return (
            list(Course.objects.values_list("title", "slug", "recruitment_deadline", "is_active")),
            list(Application.objects.order_by("email").values_list("name", "email", "status")),
        )

    create_dummy_data(**SMALL, seed=7)
    first = snapshot()
    Application.objects.all().delete()
    Course.objects.all().delete()
    Category.objects.all().delete()
    create_dummy_data(**SMALL, seed=7)

    assert snapshot() == first


@pytest.mark.django_db
def test_stops_without_inserting_when_courses_exist(application: Application) -> None:
    with pytest.raises(CommandError, match="이미"):
        create_dummy_data(**SMALL)

    assert list(Course.objects.values_list("title", flat=True)) == [application.course.title]
    assert list(Application.objects.all()) == [application]
    assert Category.objects.count() == 1
