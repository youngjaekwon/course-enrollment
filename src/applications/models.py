from typing import Self

from django.db import models
from django.utils import timezone

from common.models import PublicIdModel
from courses.models import Course


class ApplicationStatus(models.TextChoices):
    RECEIVED = "RECEIVED", "접수"
    REVIEWING = "REVIEWING", "확인중"
    COMPLETED = "COMPLETED", "완료"
    CANCELED = "CANCELED", "취소"


class ApplicationQuerySet(models.QuerySet["Application"]):
    def with_course(self) -> Self:
        return self.select_related("course")

    def confirmation_recipients(self) -> Self:
        return self.exclude(status=ApplicationStatus.CANCELED)

    def reminder_recipients(self) -> Self:
        return self.exclude(status__in=(ApplicationStatus.CANCELED, ApplicationStatus.COMPLETED))


class Application(PublicIdModel):
    course = models.ForeignKey(
        Course, on_delete=models.PROTECT, related_name="applications", db_index=False
    )
    name = models.CharField(max_length=50)
    phone = models.CharField(max_length=13, blank=True)
    email = models.EmailField()
    postal_code = models.CharField(max_length=5)
    address = models.CharField(max_length=200)
    address_detail = models.CharField(max_length=200, blank=True)
    contact_date = models.DateField()
    status = models.CharField(
        max_length=20, choices=ApplicationStatus, default=ApplicationStatus.RECEIVED
    )
    admin_memo = models.TextField(blank=True)
    admin_memo_updated_at = models.DateTimeField(null=True, blank=True)
    agreed_at = models.DateTimeField()
    confirmation_sent_at = models.DateTimeField(null=True, blank=True)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ApplicationQuerySet.as_manager()

    class Meta:
        ordering = ("-created_at", "-id")
        constraints = (
            models.UniqueConstraint(
                fields=("course", "email"), name="application_unique_course_email"
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=ApplicationStatus.values),
                name="application_valid_status",
            ),
        )
        indexes = (
            models.Index(fields=("status",), name="application_status_idx"),
            models.Index(fields=("contact_date",), name="application_contact_date_idx"),
        )

    def __str__(self) -> str:
        return f"{self.name} <{self.email}>"


def change_status(applications: models.QuerySet[Application], status: str) -> int:
    return applications.update(status=status, updated_at=timezone.now())


def count_by_status(applications: models.QuerySet[Application]) -> dict[str, int]:
    counts = dict(applications.order_by().values_list("status").annotate(models.Count("id")))
    return {each: counts.get(each, 0) for each in ApplicationStatus.values}
