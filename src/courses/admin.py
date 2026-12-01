from typing import TYPE_CHECKING, ClassVar, override

from django.contrib import admin

from courses.models import Category, Course, CurriculumItem

if TYPE_CHECKING:
    from collections.abc import Sequence

    from django.http import HttpRequest


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin[Category]):
    list_display = ("name", "slug", "order")
    prepopulated_fields: ClassVar[dict[str, Sequence[str]]] = {"slug": ("name",)}


class CurriculumItemInline(admin.TabularInline[CurriculumItem, Course]):
    model = CurriculumItem
    extra = 1


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin[Course]):
    list_display = (
        "title",
        "slug",
        "category",
        "level",
        "delivery_mode",
        "start_date",
        "end_date",
        "recruitment_deadline",
        "is_active",
        "created_at",
    )
    list_filter = ("is_active", "category", "level", "delivery_mode", "recruitment_deadline")
    search_fields = ("title",)
    readonly_fields = ("created_at",)
    inlines = (CurriculumItemInline,)

    @override
    def get_readonly_fields(
        self, request: HttpRequest, obj: Course | None = None
    ) -> tuple[str, ...]:
        if obj is None:
            return self.readonly_fields
        return ("slug", *self.readonly_fields)
