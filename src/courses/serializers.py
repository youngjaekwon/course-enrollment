from typing import Any

from django.db.models import Q
from rest_framework import serializers

from common.serializers import QueryFilterSerializer
from courses.models import (
    CLOSING_SOON_DAYS,
    Category,
    Course,
    CourseLevel,
    CourseQuerySet,
    CurriculumItem,
    DeliveryMode,
    closing_soon_condition,
    search_condition,
)

SEARCH_MAX_LENGTH = 100
COURSE_PAGE_SIZES = (20, 40)
COURSE_ORDERINGS = (
    ("recruitment_deadline", "마감 임박순"),
    ("-created_at", "최신순"),
    ("title", "이름순"),
)


class CategorySerializer(serializers.ModelSerializer[Category]):
    class Meta:
        model = Category
        fields = ("slug", "name")


class CurriculumItemSerializer(serializers.ModelSerializer[CurriculumItem]):
    class Meta:
        model = CurriculumItem
        fields = ("title", "description")


class CourseSummarySerializer(serializers.ModelSerializer[Course]):
    image = serializers.CharField(
        source="image_src",
        read_only=True,
        allow_null=True,
        help_text=(
            "줄인 이미지 가운데 가장 큰 것의 주소입니다. "
            "줄인 이미지가 없으면 원본 주소이고, 이미지가 없으면 null입니다."
        ),
    )
    image_srcset = serializers.CharField(
        read_only=True,
        help_text="`<img srcset>`에 넣는 줄인 이미지 주소와 폭입니다. 없으면 빈 문자열입니다.",
    )
    category = CategorySerializer(read_only=True)
    level_label = serializers.CharField(source="get_level_display", read_only=True)
    delivery_mode_label = serializers.CharField(source="get_delivery_mode_display", read_only=True)
    curriculum_count = serializers.IntegerField(read_only=True)
    duration_label = serializers.CharField(
        read_only=True, help_text="교육 기간입니다. 7일 이상이면 주, 그보다 짧으면 일로 셉니다."
    )
    days_until_deadline = serializers.IntegerField(
        read_only=True, help_text="오늘부터 모집 마감일까지 남은 날수입니다. 마감 당일은 0입니다."
    )
    d_day_label = serializers.CharField(
        read_only=True,
        help_text="모집 마감까지 남은 날을 D-3, 마감 당일은 D-day로 적은 문구입니다.",
    )
    is_closing_soon = serializers.BooleanField(
        read_only=True, help_text=f"모집 마감까지 {CLOSING_SOON_DAYS}일 이하로 남았는지입니다."
    )

    class Meta:
        model = Course
        fields = (
            "slug",
            "title",
            "summary",
            "image",
            "image_srcset",
            "category",
            "level",
            "level_label",
            "delivery_mode",
            "delivery_mode_label",
            "start_date",
            "end_date",
            "recruitment_deadline",
            "curriculum_count",
            "duration_label",
            "days_until_deadline",
            "d_day_label",
            "is_closing_soon",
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
            "image_srcset",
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


class CourseFilterSerializer(QueryFilterSerializer):
    search = serializers.CharField(
        required=False,
        max_length=SEARCH_MAX_LENGTH,
        help_text="교육명과 한 줄 소개에서 찾습니다. 띄어 쓴 낱말이 모두 들어 있는 교육입니다.",
    )
    category = serializers.SlugRelatedField(
        slug_field="slug",
        queryset=Category.objects.all(),
        many=True,
        required=False,
        help_text="분야 slug입니다. 여러 번 주면 그중 한 분야에 속한 교육입니다.",
    )
    level = serializers.MultipleChoiceField(
        choices=CourseLevel.choices,
        required=False,
        help_text="여러 번 주면 그중 한 난이도인 교육입니다.",
    )
    delivery_mode = serializers.MultipleChoiceField(
        choices=DeliveryMode.choices,
        required=False,
        help_text="여러 번 주면 그중 한 진행 방식인 교육입니다.",
    )
    closing_soon = serializers.BooleanField(
        required=False,
        help_text=f"모집 마감까지 {CLOSING_SOON_DAYS}일 이하로 남은 교육만 봅니다.",
    )

    def conditions(self) -> dict[str, Q]:
        filters: dict[str, Any] = self.validated_data
        conditions: dict[str, Q] = {}
        if terms := filters.get("search", "").split():
            conditions["search"] = search_condition(terms)
        if categories := filters.get("category"):
            conditions["category"] = Q(category__in=categories)
        if levels := filters.get("level"):
            conditions["level"] = Q(level__in=levels)
        if modes := filters.get("delivery_mode"):
            conditions["delivery_mode"] = Q(delivery_mode__in=modes)
        if filters.get("closing_soon"):
            conditions["closing_soon"] = closing_soon_condition()
        return conditions


class CourseListFilterSerializer(CourseFilterSerializer):
    ordering = serializers.ChoiceField(
        choices=COURSE_ORDERINGS,
        required=False,
        help_text="없으면 등록 순서입니다. 값이 같은 교육은 등록 순서로 놓습니다.",
    )

    def courses(self) -> CourseQuerySet:
        courses = Course.objects.listed().filter(*self.conditions().values())
        return courses.sorted_by(self.validated_data.get("ordering"))


class CourseListPageSerializer(CourseListFilterSerializer):
    page_size = serializers.ChoiceField(choices=COURSE_PAGE_SIZES, required=False)


class CourseFacetsSerializer(serializers.Serializer[dict[str, Any]]):
    count = serializers.IntegerField(help_text="모든 조건에 맞는 교육 수입니다.")
    category = serializers.DictField(
        child=serializers.IntegerField(),
        help_text="분야 slug별 교육 수입니다. 분야 조건만 빼고 셉니다.",
    )
    level = serializers.DictField(
        child=serializers.IntegerField(),
        help_text="난이도별 교육 수입니다. 난이도 조건만 빼고 셉니다.",
    )
    delivery_mode = serializers.DictField(
        child=serializers.IntegerField(),
        help_text="진행 방식별 교육 수입니다. 진행 방식 조건만 빼고 셉니다.",
    )
    closing_soon = serializers.IntegerField(
        help_text="마감 임박 교육 수입니다. 마감 임박 조건만 빼고 셉니다."
    )
