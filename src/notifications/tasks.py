import datetime as dt

import structlog
from celery import shared_task
from django.utils import timezone
from structlog.contextvars import bound_contextvars

from applications.models import Application
from notifications.services import MailServerError, send_mail_once

MAIL_SERVER_ERRORS = (MailServerError,)
RESEND_AFTER = dt.timedelta(minutes=30)
GIVE_UP_AFTER = dt.timedelta(days=1)

logger = structlog.get_logger(__name__)


@shared_task(autoretry_for=MAIL_SERVER_ERRORS, retry_backoff=True, max_retries=10)
def send_confirmation_mail(application_id: int) -> None:
    with bound_contextvars(application_id=application_id, mail="confirmation"):
        send_mail_once(
            Application.objects.confirmation_recipients().filter(pk=application_id),
            sent_at_field="confirmation_sent_at",
            failed_at_field="confirmation_failed_at",
            subject_template="[{course}] 신청이 접수되었습니다",
            template_name="notifications/confirmation_mail",
        )


@shared_task(autoretry_for=MAIL_SERVER_ERRORS, retry_backoff=True, max_retries=10)
def send_reminder_mail(application_id: int) -> None:
    with bound_contextvars(application_id=application_id, mail="reminder"):
        send_mail_once(
            Application.objects.reminder_recipients().filter(pk=application_id),
            sent_at_field="reminder_sent_at",
            failed_at_field="reminder_failed_at",
            subject_template="[{course}] 오늘 담당자가 연락드립니다",
            template_name="notifications/reminder_mail",
        )


@shared_task
def resend_unsent_confirmation_mails() -> None:
    now = timezone.now()
    unsent_ids = (
        Application.objects.confirmation_recipients()
        .filter(
            confirmation_sent_at__isnull=True,
            confirmation_failed_at__isnull=True,
            created_at__range=(now - GIVE_UP_AFTER, now - RESEND_AFTER),
        )
        .values_list("pk", flat=True)
    )
    for application_id in unsent_ids:
        logger.info("confirmation_mail_requeued", application_id=application_id)
        send_confirmation_mail.delay(application_id)


@shared_task
def send_due_reminder_mails() -> None:
    due_ids = (
        Application.objects.reminder_recipients()
        .filter(
            contact_date=timezone.localdate(),
            reminder_sent_at__isnull=True,
            reminder_failed_at__isnull=True,
        )
        .values_list("pk", flat=True)
    )
    for application_id in due_ids:
        send_reminder_mail.delay(application_id)
