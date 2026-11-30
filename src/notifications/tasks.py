import datetime as dt

from celery import shared_task
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import timezone

from applications.models import Application, ApplicationStatus

MAIL_SERVER_ERRORS = (OSError,)
RESEND_AFTER = dt.timedelta(minutes=30)
GIVE_UP_AFTER = dt.timedelta(days=1)


@shared_task(autoretry_for=MAIL_SERVER_ERRORS, retry_backoff=True, max_retries=10)
def send_confirmation_mail(application_id: int) -> None:
    claimed_at = timezone.now()
    unsent = Application.objects.filter(
        pk=application_id, confirmation_sent_at__isnull=True
    ).exclude(status=ApplicationStatus.CANCELED)
    if not unsent.update(confirmation_sent_at=claimed_at):
        return
    application = Application.objects.select_related("course").get(pk=application_id)
    try:
        send_mail(
            subject=f"[{application.course.title}] 신청이 접수되었습니다",
            message=render_to_string(
                "notifications/confirmation_mail.txt", {"application": application}
            ),
            from_email=None,
            recipient_list=[application.email],
        )
    except Exception:
        Application.objects.filter(pk=application_id, confirmation_sent_at=claimed_at).update(
            confirmation_sent_at=None
        )
        raise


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
        send_confirmation_mail.delay(application_id)
