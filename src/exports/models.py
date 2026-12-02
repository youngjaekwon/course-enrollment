from django.db import models

from common.models import PublicIdModel


class SheetsExportStatus(models.TextChoices):
    QUEUED = "QUEUED", "대기"
    SUCCEEDED = "SUCCEEDED", "완료"
    FAILED = "FAILED", "실패"


class SheetsExport(PublicIdModel):
    status = models.CharField(
        "상태", max_length=20, choices=SheetsExportStatus, default=SheetsExportStatus.QUEUED
    )
    application_count = models.PositiveIntegerField("건수")
    worksheet_title = models.CharField("시트 이름", max_length=100, blank=True)
    worksheet_url = models.URLField("시트 주소", max_length=500, blank=True)
    error = models.TextField("실패 사유", blank=True)
    created_at = models.DateTimeField("내보낸 시각", auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")
        verbose_name = "내보내기 기록"
        verbose_name_plural = "내보내기 기록"
        constraints = (
            models.CheckConstraint(
                condition=models.Q(status__in=SheetsExportStatus.values),
                name="sheets_export_valid_status",
            ),
        )

    def __str__(self) -> str:
        return str(self.public_id)
