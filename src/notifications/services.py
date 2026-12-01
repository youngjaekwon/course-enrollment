from typing import TYPE_CHECKING

import structlog
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import timezone
from opentelemetry import metrics, trace

if TYPE_CHECKING:
    from django.db.models import QuerySet

    from applications.models import Application

logger = structlog.get_logger(__name__)
tracer = trace.get_tracer(__name__)
mail_deliveries = metrics.get_meter(__name__).create_counter("mail.deliveries", unit="{mail}")


def send_mail_once(
    applications: QuerySet[Application],
    *,
    sent_at_field: str,
    subject_template: str,
    template_name: str,
) -> None:
    claimed_at = timezone.now()
    unsent = applications.filter(**{f"{sent_at_field}__isnull": True})
    if not unsent.update(**{sent_at_field: claimed_at}):
        return
    logger.info("mail_claimed")
    recipient = applications.select_related("course").get()
    context = {
        "application": recipient,
        "course_url": f"{settings.SITE_URL}/courses/{recipient.course.slug}/",
        "site_url": settings.SITE_URL,
        "contact_email": settings.CONTACT_EMAIL,
        "contact_phone": settings.CONTACT_PHONE,
    }
    try:
        with tracer.start_as_current_span("send_mail"):
            send_mail(
                subject=subject_template.format(course=recipient.course.title),
                message=render_to_string(f"{template_name}.txt", context),
                html_message=render_to_string(f"{template_name}.html", context),
                from_email=None,
                recipient_list=[recipient.email],
            )
    except Exception:
        applications.filter(**{sent_at_field: claimed_at}).update(**{sent_at_field: None})
        logger.exception("mail_send_failed")
        mail_deliveries.add(1, {"outcome": "failed"})
        raise
    logger.info("mail_sent")
    mail_deliveries.add(1, {"outcome": "sent"})
