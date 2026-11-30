from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from applications.models import Application
from notifications.tasks import send_confirmation_mail


@receiver(post_save, sender=Application)
def queue_confirmation_mail(instance: Application, *, created: bool, **_: object) -> None:
    if not created:
        return
    application_id = instance.pk
    transaction.on_commit(lambda: send_confirmation_mail.delay(application_id), robust=True)
