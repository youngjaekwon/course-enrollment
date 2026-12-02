import datetime as dt
import math
from io import BytesIO
from pathlib import PurePosixPath
from typing import TYPE_CHECKING, Self

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import models, transaction
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.utils.text import slugify
from PIL import Image, ImageOps

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator

    from django.db.models.base import ModelBase
    from django.db.models.fields.files import FieldFile

SLUG_MAX_LENGTH = 100
CLOSING_SOON_DAYS = 7
DAYS_PER_WEEK = 7
RELATED_COURSE_LIMIT = 4
IMAGE_WIDTHS = (480, 960, 1280)
IMAGE_ASPECT_RATIO = 16 / 9
IMAGE_QUALITY = 82


def slugify_title(title: str) -> str:
    return slugify(title, allow_unicode=True)


def validate_sluggable_title(title: str) -> None:
    if not slugify_title(title):
        message = "제목에 글자나 숫자가 하나 이상 있어야 합니다."
        raise ValidationError(message)


def validate_unchanged_by_slugify(slug: str) -> None:
    if slugify_title(slug) != slug:
        message = "소문자, 숫자, 한글을 하이픈 하나로 이어 적어야 합니다."
        raise ValidationError(message)


def resized_images(image: FieldFile) -> Iterator[tuple[int, str, ContentFile[bytes]]]:
    with Image.open(image) as original:
        upright = ImageOps.exif_transpose(original)
        transparent = upright.has_transparency_data
        image_format, mode, extension = (
            ("PNG", "RGBA", "png") if transparent else ("JPEG", "RGB", "jpg")
        )
        icc_profile = original.info.get("icc_profile") if upright.mode == mode else None
        converted = upright.convert(mode)
        largest = min(upright.width, round(upright.height * IMAGE_ASPECT_RATIO))
        for width in sorted({min(width, largest) for width in IMAGE_WIDTHS}):
            buffer = BytesIO()
            resized = ImageOps.fit(converted, (width, round(width / IMAGE_ASPECT_RATIO)))
            resized.save(buffer, image_format, quality=IMAGE_QUALITY, icc_profile=icc_profile)
            yield width, f"{width}w.{extension}", ContentFile(buffer.getvalue())


def closing_soon_condition() -> models.Q:
    today = timezone.localdate()
    last_day = today + dt.timedelta(days=CLOSING_SOON_DAYS)
    return models.Q(recruitment_deadline__range=(today, last_day))


def search_condition(terms: Iterable[str]) -> models.Q:
    return models.Q(
        *(models.Q(title__icontains=term) | models.Q(summary__icontains=term) for term in terms)
    )


class Category(models.Model):
    name = models.CharField("이름", max_length=50, unique=True)
    slug = models.SlugField("슬러그", max_length=50, unique=True, allow_unicode=True)
    order = models.PositiveIntegerField("순서", default=0)

    class Meta:
        ordering = ("order", "id")
        verbose_name = "분야"
        verbose_name_plural = "분야"

    def __str__(self) -> str:
        return self.name


class CourseLevel(models.TextChoices):
    INTRODUCTORY = "INTRODUCTORY", "입문"
    BEGINNER = "BEGINNER", "초급"
    INTERMEDIATE = "INTERMEDIATE", "중급"


class DeliveryMode(models.TextChoices):
    ONLINE = "ONLINE", "온라인"
    OFFLINE = "OFFLINE", "오프라인"
    BLENDED = "BLENDED", "온오프라인"


class CourseQuerySet(models.QuerySet["Course"]):
    def active(self) -> Self:
        return self.filter(is_active=True)

    def recruiting(self) -> Self:
        return self.filter(recruitment_deadline__gte=timezone.localdate())

    def with_category(self) -> Self:
        return self.select_related("category")

    def listed(self) -> Self:
        return self.active().recruiting().with_category().with_curriculum_count()

    def with_curriculum(self) -> Self:
        return self.prefetch_related("curriculum_items")

    def sorted_by(self, ordering: str | None) -> Self:
        return self.order_by(ordering, "id") if ordering else self

    def related_to(self, course: Course) -> Self:
        if course.category_id is None:
            return self.none()
        return (
            self.active()
            .recruiting()
            .filter(category=course.category_id)
            .exclude(pk=course.pk)
            .with_category()
            .order_by("recruitment_deadline", "id")[:RELATED_COURSE_LIMIT]
        )

    def with_curriculum_count(self) -> Self:
        counts = (
            CurriculumItem.objects.filter(course=models.OuterRef("pk"))
            .values("course")
            .annotate(count=models.Count("pk"))
            .values("count")
        )
        return self.annotate(curriculum_count=Coalesce(models.Subquery(counts), 0))


class Course(models.Model):
    title = models.CharField("제목", max_length=100, validators=[validate_sluggable_title])
    slug = models.SlugField(
        "슬러그",
        max_length=SLUG_MAX_LENGTH,
        unique=True,
        allow_unicode=True,
        blank=True,
        validators=[validate_unchanged_by_slugify],
        help_text="비워 두면 제목으로 만듭니다. 저장한 뒤에는 바꿀 수 없습니다.",
    )
    summary = models.CharField("요약", max_length=200)
    description = models.TextField("교육 소개")
    image = models.ImageField("이미지", upload_to="courses/", blank=True)
    image_variants = models.JSONField("줄인 이미지", default=list, editable=False)
    is_active = models.BooleanField("공개", default=True)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, null=True, related_name="courses", verbose_name="분야"
    )
    level = models.CharField("난이도", max_length=20, choices=CourseLevel)
    delivery_mode = models.CharField("진행 방식", max_length=20, choices=DeliveryMode)
    start_date = models.DateField("시작일")
    end_date = models.DateField("종료일")
    recruitment_deadline = models.DateField("모집 마감")
    created_at = models.DateTimeField("등록일시", auto_now_add=True)

    objects = CourseQuerySet.as_manager()

    class Meta:
        ordering = ("created_at", "id")
        verbose_name = "교육"
        verbose_name_plural = "교육"
        constraints = (
            models.CheckConstraint(
                condition=models.Q(level__in=["", *CourseLevel.values]),
                name="course_valid_level",
            ),
            models.CheckConstraint(
                condition=models.Q(delivery_mode__in=["", *DeliveryMode.values]),
                name="course_valid_delivery_mode",
            ),
            models.CheckConstraint(
                condition=models.Q(start_date__lte=models.F("end_date")),
                name="course_start_not_after_end",
                violation_error_message="시작일은 종료일보다 늦을 수 없습니다.",
            ),
            models.CheckConstraint(
                condition=models.Q(recruitment_deadline__lte=models.F("start_date")),
                name="course_deadline_not_after_start",
                violation_error_message="모집 마감일은 시작일보다 늦을 수 없습니다.",
            ),
        )
        indexes = (
            models.Index(
                fields=("recruitment_deadline", "id"),
                condition=models.Q(is_active=True),
                name="course_open_deadline_idx",
            ),
        )

    def __str__(self) -> str:
        return self.title

    def save(
        self,
        *,
        force_insert: bool | tuple[ModelBase, ...] = False,
        force_update: bool = False,
        using: str | None = None,
        update_fields: Iterable[str] | None = None,
    ) -> None:
        if not self.slug:
            self.slug = self._unique_slug_from_title()
        stored = Course.objects.only("image", "image_variants").filter(pk=self.pk).first()
        image_changed = self.image.name != (stored.image.name if stored else "")
        if image_changed:
            self.image_variants = self._save_image_variants() if self.image else []
        super().save(
            force_insert=force_insert,
            force_update=force_update,
            using=using,
            update_fields=update_fields,
        )
        if stored and image_changed:
            stored.delete_image_files_on_commit()

    @property
    def image_src(self) -> str | None:
        if self.image_variants:
            _, largest = self.image_variants[-1]
            return self.image.storage.url(largest)
        return self.image.url if self.image else None

    @property
    def image_srcset(self) -> str:
        storage = self.image.storage
        return ", ".join(f"{storage.url(name)} {width}w" for width, name in self.image_variants)

    @property
    def duration_label(self) -> str:
        days = (self.end_date - self.start_date).days + 1
        if days < DAYS_PER_WEEK:
            return f"{days}일"
        return f"{math.ceil(days / DAYS_PER_WEEK)}주"

    @property
    def days_until_deadline(self) -> int:
        return (self.recruitment_deadline - timezone.localdate()).days

    @property
    def is_recruiting(self) -> bool:
        return self.days_until_deadline >= 0

    @property
    def d_day_label(self) -> str:
        days = self.days_until_deadline
        if days < 0:
            return "모집 마감"
        return f"D-{days}" if days else "D-day"

    @property
    def is_closing_soon(self) -> bool:
        return 0 <= self.days_until_deadline <= CLOSING_SOON_DAYS

    def delete_image_files_on_commit(self) -> None:
        if not self.image:
            return
        for name in (self.image.name, *(name for _, name in self.image_variants)):
            self._delete_image_file_on_commit(name)

    def _delete_image_file_on_commit(self, name: str) -> None:
        storage = self.image.storage
        transaction.on_commit(lambda: storage.delete(name), robust=True)

    def _save_image_variants(self) -> list[tuple[int, str]]:
        stem = PurePosixPath(str(self.image)).stem
        field, storage = self.image.field, self.image.storage
        return [
            (width, storage.save(field.generate_filename(self, f"{stem}-{suffix}"), content))
            for width, suffix, content in resized_images(self.image)
        ]

    def _unique_slug_from_title(self) -> str:
        base = slugify_title(self.title)
        candidate = base[:SLUG_MAX_LENGTH]
        sequence = 2
        while Course.objects.filter(slug=candidate).exists():
            suffix = f"-{sequence}"
            candidate = base[: SLUG_MAX_LENGTH - len(suffix)].rstrip("-_") + suffix
            sequence += 1
        return candidate


class CurriculumItem(models.Model):
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="curriculum_items", verbose_name="교육"
    )
    order = models.PositiveIntegerField("순서")
    title = models.CharField("제목", max_length=200)
    description = models.TextField("설명", blank=True)

    class Meta:
        ordering = ("order", "id")
        verbose_name = "커리큘럼 항목"
        verbose_name_plural = "커리큘럼"

    def __str__(self) -> str:
        return self.title
