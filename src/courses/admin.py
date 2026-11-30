from django.contrib import admin

from courses.models import Course, CurriculumItem


class CurriculumItemInline(admin.TabularInline[CurriculumItem, Course]):
    model = CurriculumItem
    extra = 1


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin[Course]):
    list_display = ("title", "slug", "is_active")
    list_filter = ("is_active",)
    search_fields = ("title",)
    readonly_fields = ("slug",)
    inlines = (CurriculumItemInline,)
