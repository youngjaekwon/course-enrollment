import datetime as dt

import structlog
from celery import shared_task
from django.utils import timezone
from structlog.contextvars import bound_contextvars

from applications.models import Application, ApplicationStatus
from notifications.services import send_mail_once

MAIL_SERVER_ERRORS = (OSError,)
RESEND_AFTER = dt.timedelta(minutes=30)
GIVE_UP_AFTER = dt.timedelta(days=1)
NO_REMINDER_STATUSES = (ApplicationStatus.CANCELED, ApplicationStatus.COMPLETED)

logger = structlog.get_logger(__name__)


@shared_task(autoretry_for=MAIL_SERVER_ERRORS, retry_backoff=True, max_retries=10)
def send_confirmation_mail(application_id: int) -> None:
    with bound_contextvars(application_id=application_id, mail="confirmation"):
        send_mail_once(
            Application.objects.filter(pk=application_id).exclude(
                status=ApplicationStatus.CANCELED
            ),
            sent_at_field="confirmation_sent_at",
            subject_template="[{course}] 신청이 접수되었습니다",
            body_template="notifications/confirmation_mail.txt",
        )


@shared_task(autoretry_for=MAIL_SERVER_ERRORS, retry_backoff=True, max_retries=10)
def send_reminder_mail(application_id: int) -> None:
    with bound_contextvars(application_id=application_id, mail="reminder"):
        send_mail_once(
            Application.objects.filter(pk=application_id).exclude(status__in=NO_REMINDER_STATUSES),
            sent_at_field="reminder_sent_at",
            subject_template="[{course}] 오늘은 연락 가능 날짜입니다",
            body_template="notifications/reminder_mail.txt",
        )


@shared_task
def resend_unsent_confirmation_mails() -> None:
    now = timezone.now()
    unsent_ids = (
        Application.objects.filter(
            confirmation_sent_at__isnull=True,
            created_at__range=(now - GIVE_UP_AFTER, now - RESEND_AFTER),
        )
        .exclude(status=ApplicationStatus.CANCELED)
        .values_list("pk", flat=True)
    )
    for application_id in unsent_ids:
        logger.info("confirmation_mail_requeued", application_id=application_id)
        send_confirmation_mail.delay(application_id)


@shared_task
def send_due_reminder_mails() -> None:
    due_ids = (
        Application.objects.filter(contact_date=timezone.localdate(), reminder_sent_at__isnull=True)
        .exclude(status__in=NO_REMINDER_STATUSES)
        .values_list("pk", flat=True)
    )
    for application_id in due_ids:
        send_reminder_mail.delay(application_id)
