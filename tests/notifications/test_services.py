import traceback
from typing import TYPE_CHECKING

import pytest
from django.utils import timezone
from structlog.processors import format_exc_info
from structlog.testing import capture_logs

from notifications.services import MailRejectedError, MailServerError
from notifications.tasks import send_confirmation_mail, send_reminder_mail

if TYPE_CHECKING:
    from collections.abc import Callable

    from celery import Task
    from django.core.mail import EmailMessage
    from pytest_django.fixtures import Settings

    from applications.models import Application


@pytest.mark.django_db
def test_sending_twice_delivers_and_counts_one_mail(
    application: Application, mailoutbox: list[EmailMessage], counter_total: Callable[..., int]
) -> None:
    sent_before = counter_total("mail.deliveries", outcome="sent")

    send_confirmation_mail(application.pk)
    send_confirmation_mail(application.pk)

    assert len(mailoutbox) == 1
    assert counter_total("mail.deliveries", outcome="sent") == sent_before + 1
    application.refresh_from_db()
    assert application.confirmation_sent_at is not None


@pytest.mark.django_db
@pytest.mark.usefixtures("unreachable_mail_server")
def test_failed_delivery_releases_claim_for_next_attempt(
    application: Application, mailoutbox: list[EmailMessage], settings: Settings
) -> None:
    with pytest.raises(MailServerError):
        send_confirmation_mail(application.pk)
    application.refresh_from_db()
    unsent_while_down = application.confirmation_sent_at is None

    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    send_confirmation_mail(application.pk)

    assert unsent_while_down
    assert len(mailoutbox) == 1


@pytest.mark.django_db
@pytest.mark.usefixtures("unreachable_mail_server")
def test_failed_delivery_is_logged_as_error_and_counted(
    application: Application, counter_total: Callable[..., int]
) -> None:
    failed_before = counter_total("mail.deliveries", outcome="failed")

    with capture_logs() as logs, pytest.raises(MailServerError):
        send_confirmation_mail(application.pk)

    assert [(log["event"], log["log_level"]) for log in logs] == [
        ("mail_claimed", "info"),
        ("mail_send_failed", "error"),
    ]
    assert counter_total("mail.deliveries", outcome="failed") == failed_before + 1


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("code", "failure"),
    [(550, MailRejectedError), (450, MailServerError)],
    ids=["permanent", "temporary"],
)
def test_refused_recipient_is_logged_with_error_type_and_code_but_no_address(
    application: Application,
    start_refusing_mail_server: Callable[[int], list[str]],
    code: int,
    failure: type[Exception],
) -> None:
    start_refusing_mail_server(code)

    with capture_logs(processors=[format_exc_info]) as logs, pytest.raises(failure) as raised:
        send_confirmation_mail(application.pk)

    [logged] = [log["exception"] for log in logs if log["event"] == "mail_send_failed"]
    raised_traceback = "".join(traceback.format_exception(raised.value))
    assert f"('SMTPRecipientsRefused', {code})" in logged
    assert application.email not in logged
    assert application.email not in raised_traceback


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("send", "mail"),
    [(send_confirmation_mail, "confirmation"), (send_reminder_mail, "reminder")],
    ids=["confirmation", "reminder"],
)
def test_refused_recipient_is_recorded_as_refused_not_sent_and_not_mailed_again(
    application: Application,
    start_refusing_mail_server: Callable[[int], list[str]],
    send: Task[[int], None],
    mail: str,
) -> None:
    refused = start_refusing_mail_server(550)
    before = timezone.now()

    with pytest.raises(MailRejectedError):
        send(application.pk)
    send(application.pk)

    assert len(refused) == 1
    application.refresh_from_db()
    assert getattr(application, f"{mail}_sent_at") is None
    assert before <= getattr(application, f"{mail}_failed_at") <= timezone.now()
