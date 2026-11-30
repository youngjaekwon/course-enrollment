import datetime as dt
from typing import TYPE_CHECKING

import pytest
from django.utils import timezone
from django_celery_beat.models import PeriodicTask

from applications.models import Application, ApplicationStatus
from notifications.tasks import resend_unsent_confirmation_mails, send_confirmation_mail

if TYPE_CHECKING:
    from django.core.mail import EmailMessage
    from pytest_django.fixtures import Settings

    from courses.models import Course


@pytest.fixture
def application(course: Course) -> Application:
    return Application.objects.create(
        course=course,
        name="홍길동",
        email="hong@example.com",
        postal_code="06236",
        address="서울특별시 강남구 테헤란로 152",
        contact_date=timezone.localdate(),
        agreed_at=timezone.now(),
    )


@pytest.mark.django_db
def test_running_twice_sends_one_mail(
    application: Application, mailoutbox: list[EmailMessage]
) -> None:
    send_confirmation_mail.delay(application.pk)
    send_confirmation_mail.delay(application.pk)

    assert len(mailoutbox) == 1
    application.refresh_from_db()
    assert application.confirmation_sent_at is not None


@pytest.mark.django_db
def test_confirmation_is_not_sent_once_application_is_canceled(
    application: Application, mailoutbox: list[EmailMessage]
) -> None:
    Application.objects.filter(pk=application.pk).update(status=ApplicationStatus.CANCELED)

    send_confirmation_mail.delay(application.pk)

    assert mailoutbox == []


@pytest.mark.django_db
@pytest.mark.usefixtures("unreachable_mail_server")
def test_failed_delivery_is_sent_by_a_later_attempt(
    application: Application, mailoutbox: list[EmailMessage], settings: Settings
) -> None:
    send_confirmation_mail.delay(application.pk)
    application.refresh_from_db()
    unsent_while_down = application.confirmation_sent_at is None

    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    send_confirmation_mail.delay(application.pk)

    assert unsent_while_down
    assert len(mailoutbox) == 1


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("age", "resent"),
    [
        (dt.timedelta(minutes=10), False),
        (dt.timedelta(minutes=31), True),
        (dt.timedelta(days=2), False),
    ],
    ids=["still-retrying", "unsent", "given-up"],
)
def test_scan_resends_unsent_mail_between_grace_period_and_give_up(
    application: Application, mailoutbox: list[EmailMessage], age: dt.timedelta, *, resent: bool
) -> None:
    Application.objects.filter(pk=application.pk).update(created_at=timezone.now() - age)

    resend_unsent_confirmation_mails.delay()

    assert len(mailoutbox) == int(resent)


@pytest.mark.django_db
def test_scan_is_scheduled_every_10_minutes() -> None:
    scan = PeriodicTask.objects.select_related("interval").get(
        task=resend_unsent_confirmation_mails.name
    )

    assert scan.enabled
    assert scan.interval is not None
    assert (scan.interval.every, scan.interval.period) == (10, "minutes")
