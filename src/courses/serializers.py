from rest_framework import serializers

from courses.models import Category, Course, CurriculumItem


class CategorySerializer(serializers.ModelSerializer[Category]):
    class Meta:
        model = Category
        fields = ("slug", "name")


class CurriculumItemSerializer(serializers.ModelSerializer[CurriculumItem]):
    class Meta:
        model = CurriculumItem
        fields = ("title", "description")


class CourseSummarySerializer(serializers.ModelSerializer[Course]):
    category = CategorySerializer(read_only=True)
    level_label = serializers.CharField(source="get_level_display", read_only=True)
    delivery_mode_label = serializers.CharField(source="get_delivery_mode_display", read_only=True)
    curriculum_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Course
        fields = (
            "slug",
            "title",
            "summary",
            "image",
            "category",
            "level",
            "level_label",
            "delivery_mode",
            "delivery_mode_label",
            "start_date",
            "end_date",
            "recruitment_deadline",
            "curriculum_count",
        )


class CourseDetailSerializer(CourseSummarySerializer):
    curriculum = CurriculumItemSerializer(source="curriculum_items", many=True, read_only=True)

    class Meta:
        model = Course
        fields = (
            "slug",
            "title",
            "summary",
            "description",
            "image",
            "category",
            "level",
            "level_label",
            "delivery_mode",
            "delivery_mode_label",
            "start_date",
            "end_date",
            "recruitment_deadline",
            "curriculum",
        )
