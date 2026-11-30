from rest_framework import serializers

from courses.models import Course, CurriculumItem


class CurriculumItemSerializer(serializers.ModelSerializer[CurriculumItem]):
    class Meta:
        model = CurriculumItem
        fields = ("title", "description")


class CourseSummarySerializer(serializers.ModelSerializer[Course]):
    class Meta:
        model = Course
        fields = ("slug", "title", "summary", "image")


class CourseDetailSerializer(serializers.ModelSerializer[Course]):
    curriculum = CurriculumItemSerializer(source="curriculum_items", many=True, read_only=True)

    class Meta:
        model = Course
        fields = ("slug", "title", "summary", "description", "image", "curriculum")
