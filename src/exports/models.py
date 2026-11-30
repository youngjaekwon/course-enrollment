import uuid

from django.db import models


class SheetsExportStatus(models.TextChoices):
    QUEUED = "QUEUED", "대기"
    SUCCEEDED = "SUCCEEDED", "완료"
    FAILED = "FAILED", "실패"


class SheetsExport(models.Model):
    public_id = models.UUIDField(default=uuid.uuid7, unique=True, editable=False)
    status = models.CharField(
        max_length=20, choices=SheetsExportStatus, default=SheetsExportStatus.QUEUED
    )
    application_count = models.PositiveIntegerField()
    worksheet_title = models.CharField(max_length=100, blank=True)
    worksheet_url = models.URLField(max_length=500, blank=True)
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")
        constraints = (
            models.CheckConstraint(
                condition=models.Q(status__in=SheetsExportStatus.values),
                name="sheets_export_valid_status",
            ),
        )

    def __str__(self) -> str:
        return str(self.public_id)
