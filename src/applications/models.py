import re
from typing import TYPE_CHECKING, Self

from django.db import models
from django.utils import timezone

from common.models import PublicIdModel
from courses.models import Course

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

PHONE_PATTERN = re.compile(r"(01[016789]|02|0[3-6][1-5]|070)-?([0-9]{3,4})-?([0-9]{4})")
NAME_MAX_LENGTH = 50
EMAIL_MAX_LENGTH = 254
ADDRESS_MAX_LENGTH = 200
HANGUL_SYLLABLE_START = ord("가")
FINAL_CONSONANT_COUNT = 28
FINALS_TAKING_RO = (0, 8)


class ApplicationStatus(models.TextChoices):
    RECEIVED = "RECEIVED", "접수"
    REVIEWING = "REVIEWING", "확인중"
    COMPLETED = "COMPLETED", "완료"
    CANCELED = "CANCELED", "취소"


def hyphenated_phone(value: str) -> str | None:
    match = PHONE_PATTERN.fullmatch(value)
    return "-".join(match.groups()) if match else None


def toward(word: str) -> str:
    final = (ord(word[-1]) - HANGUL_SYLLABLE_START) % FINAL_CONSONANT_COUNT
    return f"{word}로" if final in FINALS_TAKING_RO else f"{word}으로"


def search_condition(terms: Iterable[str]) -> models.Q:
    return models.Q(
        *(
            models.Q(name__icontains=term)
            | models.Q(email__icontains=term)
            | models.Q(phone__icontains=hyphenated_phone(term) or term)
            for term in terms
        )
    )


class ApplicationQuerySet(models.QuerySet["Application"]):
    def with_course(self) -> Self:
        return self.select_related("course")

    def sorted_by(self, ordering: str | None) -> Self:
        return self.order_by(ordering, "-id") if ordering else self

    def confirmation_recipients(self) -> Self:
        return self.exclude(status=ApplicationStatus.CANCELED)

    def reminder_recipients(self) -> Self:
        return self.exclude(status__in=(ApplicationStatus.CANCELED, ApplicationStatus.COMPLETED))


class Application(PublicIdModel):
    course = models.ForeignKey(
        Course,
        on_delete=models.PROTECT,
        related_name="applications",
        db_index=False,
        verbose_name="교육",
    )
    name = models.CharField("이름", max_length=NAME_MAX_LENGTH)
    phone = models.CharField("전화번호", max_length=13, blank=True)
    email = models.EmailField("이메일", max_length=EMAIL_MAX_LENGTH)
    postal_code = models.CharField("우편번호", max_length=5)
    address = models.CharField("주소", max_length=ADDRESS_MAX_LENGTH)
    address_detail = models.CharField("상세 주소", max_length=ADDRESS_MAX_LENGTH, blank=True)
    contact_date = models.DateField("연락 가능 날짜")
    status = models.CharField(
        "상태", max_length=20, choices=ApplicationStatus, default=ApplicationStatus.RECEIVED
    )
    admin_memo = models.TextField("관리자 메모", blank=True)
    admin_memo_updated_at = models.DateTimeField("메모 저장일시", null=True, blank=True)
    agreed_at = models.DateTimeField("개인정보 동의 일시")
    confirmation_sent_at = models.DateTimeField("확인 메일 발송일시", null=True, blank=True)
    confirmation_failed_at = models.DateTimeField("확인 메일 거절일시", null=True, blank=True)
    reminder_sent_at = models.DateTimeField("안내 메일 발송일시", null=True, blank=True)
    reminder_failed_at = models.DateTimeField("안내 메일 거절일시", null=True, blank=True)
    created_at = models.DateTimeField("접수일시", auto_now_add=True)
    updated_at = models.DateTimeField("수정일시", auto_now=True)

    objects = ApplicationQuerySet.as_manager()

    class Meta:
        ordering = ("-created_at", "-id")
        verbose_name = "신청"
        verbose_name_plural = "신청"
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
        return str(self.public_id)

    @property
    def contact_date_is_submission_day(self) -> bool:
        return self.contact_date == timezone.localdate(self.created_at)


def change_status(applications: models.QuerySet[Application], status: str) -> int:
    return applications.update(status=status, updated_at=timezone.now())


def save_edits(application: Application, before: Mapping[str, object]) -> None:
    application.admin_memo = application.admin_memo.replace("\r\n", "\n")
    edited = [field for field, value in before.items() if getattr(application, field) != value]
    if "admin_memo" in edited:
        application.admin_memo_updated_at = timezone.now()
        edited.append("admin_memo_updated_at")
    application.save(update_fields=[*edited, "updated_at"])


def count_by_status(applications: models.QuerySet[Application]) -> dict[str, int]:
    counts = dict(applications.order_by().values_list("status").annotate(models.Count("id")))
    return {each: counts.get(each, 0) for each in ApplicationStatus.values}
