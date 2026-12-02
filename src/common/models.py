import uuid

from django.db import models


class PublicIdModel(models.Model):
    public_id = models.UUIDField("공개 ID", default=uuid.uuid7, unique=True, editable=False)

    class Meta:
        abstract = True
