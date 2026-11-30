from typing import TYPE_CHECKING

import pytest
from structlog.testing import capture_logs

from notifications.tasks import send_confirmation_mail

if TYPE_CHECKING:
    from collections.abc import Callable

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
    with pytest.raises(ConnectionRefusedError):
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

    with capture_logs() as logs, pytest.raises(ConnectionRefusedError):
        send_confirmation_mail(application.pk)

    assert [(log["event"], log["log_level"]) for log in logs] == [
        ("mail_claimed", "info"),
        ("mail_send_failed", "error"),
    ]
    assert counter_total("mail.deliveries", outcome="failed") == failed_before + 1
