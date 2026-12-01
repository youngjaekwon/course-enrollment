import smtplib
from typing import TYPE_CHECKING

import structlog
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import uri_to_iri
from opentelemetry import metrics, trace

if TYPE_CHECKING:
    from django.db.models import QuerySet

    from applications.models import Application

logger = structlog.get_logger(__name__)
tracer = trace.get_tracer(__name__)
mail_deliveries = metrics.get_meter(__name__).create_counter("mail.deliveries", unit="{mail}")
PERMANENT_FAILURE_CODES = range(500, 600)


class MailServerError(Exception):
    pass


class MailRejectedError(Exception):
    pass


def deliver(*, subject: str, message: str, html_message: str, recipient: str) -> None:
    with tracer.start_as_current_span("send_mail"):
        try:
            send_mail(subject, message, None, [recipient], html_message=html_message)
        except smtplib.SMTPRecipientsRefused as error:
            [(code, _)] = error.recipients.values()
            failure = MailRejectedError if code in PERMANENT_FAILURE_CODES else MailServerError
            raise failure(type(error).__name__, code) from None
        except smtplib.SMTPResponseException as error:
            raise MailServerError(type(error).__name__, error.smtp_code) from None
        except OSError as error:
            raise MailServerError(type(error).__name__) from None


def send_mail_once(
    applications: QuerySet[Application],
    *,
    sent_at_field: str,
    failed_at_field: str,
    subject_template: str,
    template_name: str,
) -> None:
    claimed_at = timezone.now()
    unsent = applications.filter(
        **{f"{sent_at_field}__isnull": True, f"{failed_at_field}__isnull": True}
    )
    if not unsent.update(**{sent_at_field: claimed_at}):
        return
    logger.info("mail_claimed")
    recipient = applications.select_related("course").get()
    context = {
        "application": recipient,
        "course_url": settings.SITE_URL
        + uri_to_iri(reverse("courses:detail", args=[recipient.course.slug])),
        "site_url": settings.SITE_URL,
        "contact_email": settings.CONTACT_EMAIL,
        "contact_phone": settings.CONTACT_PHONE,
    }
    try:
        deliver(
            subject=subject_template.format(course=recipient.course.title),
            message=render_to_string(f"{template_name}.txt", context),
            html_message=render_to_string(f"{template_name}.html", context),
            recipient=recipient.email,
        )
    except Exception as error:
        released: dict[str, object] = {sent_at_field: None}
        if isinstance(error, MailRejectedError):
            released[failed_at_field] = timezone.now()
        applications.filter(**{sent_at_field: claimed_at}).update(**released)
        logger.exception("mail_send_failed")
        mail_deliveries.add(1, {"outcome": "failed"})
        raise
    logger.info("mail_sent")
    mail_deliveries.add(1, {"outcome": "sent"})
