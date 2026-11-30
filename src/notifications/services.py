from typing import TYPE_CHECKING

from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import timezone

if TYPE_CHECKING:
    from django.db.models import QuerySet

    from applications.models import Application


def send_mail_once(
    application: QuerySet[Application],
    *,
    sent_at_field: str,
    subject_template: str,
    body_template: str,
) -> None:
    claimed_at = timezone.now()
    unsent = application.filter(**{f"{sent_at_field}__isnull": True})
    if not unsent.update(**{sent_at_field: claimed_at}):
        return
    recipient = application.select_related("course").get()
    try:
        send_mail(
            subject=subject_template.format(course=recipient.course.title),
            message=render_to_string(body_template, {"application": recipient}),
            from_email=None,
            recipient_list=[recipient.email],
        )
    except Exception:
        application.filter(**{sent_at_field: claimed_at}).update(**{sent_at_field: None})
        raise
