from typing import TYPE_CHECKING, Self

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils.text import slugify

if TYPE_CHECKING:
    from collections.abc import Iterable

    from django.db.models.base import ModelBase

SLUG_MAX_LENGTH = 100


def slugify_title(title: str) -> str:
    return slugify(title, allow_unicode=True)


def validate_sluggable_title(title: str) -> None:
    if not slugify_title(title):
        message = "제목에 글자나 숫자가 하나 이상 있어야 합니다."
        raise ValidationError(message)


class CourseQuerySet(models.QuerySet["Course"]):
    def active(self) -> Self:
        return self.filter(is_active=True)

    def with_curriculum(self) -> Self:
        return self.prefetch_related("curriculum_items")


class Course(models.Model):
    title = models.CharField(max_length=100, validators=[validate_sluggable_title])
    slug = models.SlugField(
        max_length=SLUG_MAX_LENGTH, unique=True, allow_unicode=True, editable=False
    )
    summary = models.CharField(max_length=200)
    description = models.TextField()
    image = models.ImageField(upload_to="courses/", blank=True)
    is_active = models.BooleanField(default=True)

    objects = CourseQuerySet.as_manager()

    class Meta:
        ordering = ("id",)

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
        image_before_save = self._stored_image_name()
        super().save(
            force_insert=force_insert,
            force_update=force_update,
            using=using,
            update_fields=update_fields,
        )
        if image_before_save and image_before_save != self._stored_image_name():
            storage = self.image.storage
            transaction.on_commit(lambda: storage.delete(image_before_save), robust=True)

    def _stored_image_name(self) -> str:
        return Course.objects.filter(pk=self.pk).values_list("image", flat=True).first() or ""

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
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="curriculum_items")
    order = models.PositiveIntegerField()
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ("order", "id")

    def __str__(self) -> str:
        return self.title
