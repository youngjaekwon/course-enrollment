from typing import TYPE_CHECKING, Any, override

from django.db import IntegrityError, transaction
from django.utils import timezone
from opentelemetry import metrics
from rest_framework import serializers

from applications.models import (
    Application,
    ApplicationQuerySet,
    ApplicationStatus,
    change_status,
    hyphenated_phone,
    save_edits,
    search_condition,
)
from common.frontend import korean_short_date
from common.serializers import QueryFilterSerializer
from courses.models import Course

if TYPE_CHECKING:
    import datetime as dt

DUPLICATE_APPLICATION_MESSAGE = "이 교육에 이미 신청한 이메일입니다."
INVALID_PHONE_MESSAGE = "전화번호는 010-1234-5678 형식이어야 합니다."
APPLICATION_NOT_FOUND_MESSAGE = "없는 신청입니다."
BULK_APPLICATION_LIMIT = 100
ADMIN_APPLICATION_PAGE_SIZES = (20, 50)
APPLICATION_ORDERINGS = (
    ("-created_at", "최근 접수순"),
    ("created_at", "오래된 접수순"),
    ("contact_date", "연락 가능 날짜 이른 순"),
    ("-contact_date", "연락 가능 날짜 늦은 순"),
    ("name", "이름순"),
    ("-name", "이름 역순"),
)

applications_created = metrics.get_meter(__name__).create_counter(
    "applications.created", unit="{application}"
)


class ApplicationSerializer(serializers.ModelSerializer[Application]):
    course = serializers.SlugRelatedField(
        slug_field="slug",
        label="교육",
        queryset=Course.objects.active(),
        error_messages={"does_not_exist": "신청할 수 없는 교육입니다."},
    )
    phone = serializers.CharField(
        help_text="하이픈은 넣지 않아도 됩니다. 010-1234-5678처럼 하이픈을 넣어 저장합니다."
    )
    postal_code = serializers.RegexField(
        r"^[0-9]{5}$", error_messages={"invalid": "우편번호는 숫자 5자리여야 합니다."}
    )
    privacy_agreed = serializers.ChoiceField(
        choices=(True,),
        write_only=True,
        error_messages={"invalid_choice": "개인정보 수집 및 이용에 동의해야 신청할 수 있습니다."},
    )
    website = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = Application
        fields = (
            "public_id",
            "course",
            "name",
            "phone",
            "email",
            "postal_code",
            "address",
            "address_detail",
            "contact_date",
            "privacy_agreed",
            "website",
            "created_at",
        )
        validators = ()

    def validate_course(self, course: Course) -> Course:
        if not course.is_recruiting:
            message = "모집이 마감된 교육입니다."
            raise serializers.ValidationError(message)
        return course

    def validate_email(self, email: str) -> str:
        return email.lower()

    def validate_phone(self, phone: str) -> str:
        hyphenated = hyphenated_phone(phone)
        if hyphenated is None:
            raise serializers.ValidationError(INVALID_PHONE_MESSAGE)
        return hyphenated

    def validate_contact_date(self, contact_date: dt.date) -> dt.date:
        if contact_date < timezone.localdate():
            message = "지난 날짜는 선택할 수 없습니다."
            raise serializers.ValidationError(message)
        return contact_date

    @override
    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        start_date = attrs["course"].start_date
        if attrs["contact_date"] > start_date:
            message = f"교육 시작일인 {korean_short_date(start_date)}까지 선택할 수 있습니다."
            raise serializers.ValidationError({"contact_date": [message]})
        return attrs

    @override
    def create(self, validated_data: dict[str, object]) -> Application:
        validated_data.pop("privacy_agreed")
        honeypot_filled = bool(validated_data.pop("website", ""))
        now = timezone.now()
        application = Application(**validated_data, agreed_at=now, created_at=now)
        if honeypot_filled:
            return application
        try:
            with transaction.atomic():
                application.save()
        except IntegrityError:
            if not Application.objects.filter(
                course=application.course, email=application.email
            ).exists():
                raise
            raise serializers.ValidationError({"email": [DUPLICATE_APPLICATION_MESSAGE]}) from None
        applications_created.add(1)
        return application


class AdminApplicationSerializer(serializers.ModelSerializer[Application]):
    course = serializers.SlugRelatedField[Course](slug_field="slug", label="교육", read_only=True)
    course_title = serializers.CharField(source="course.title", read_only=True)

    class Meta:
        model = Application
        fields = (
            "public_id",
            "course",
            "course_title",
            "name",
            "phone",
            "email",
            "postal_code",
            "address",
            "address_detail",
            "contact_date",
            "status",
            "admin_memo",
            "admin_memo_updated_at",
            "agreed_at",
            "confirmation_sent_at",
            "confirmation_failed_at",
            "reminder_sent_at",
            "reminder_failed_at",
            "created_at",
        )
        read_only_fields = (
            "name",
            "phone",
            "email",
            "postal_code",
            "address",
            "address_detail",
            "contact_date",
            "admin_memo_updated_at",
            "agreed_at",
            "confirmation_sent_at",
            "confirmation_failed_at",
            "reminder_sent_at",
            "reminder_failed_at",
        )

    @override
    def update(self, instance: Application, validated_data: dict[str, Any]) -> Application:
        before = {field: getattr(instance, field) for field in validated_data}
        for field, value in validated_data.items():
            setattr(instance, field, value)
        save_edits(instance, before)
        return instance


class AdminApplicationSelectionSerializer(serializers.Serializer[None]):
    public_ids = serializers.ListField(
        child=serializers.UUIDField(),
        allow_empty=False,
        max_length=BULK_APPLICATION_LIMIT,
        help_text=f"고른 신청의 public_id입니다. 한 번에 {BULK_APPLICATION_LIMIT}개까지 보냅니다.",
    )

    def delete_selected(self) -> None:
        with transaction.atomic():
            self.lock_selected().delete()

    def lock_selected(self) -> ApplicationQuerySet:
        public_ids = self.validated_data["public_ids"]
        selected = Application.objects.select_for_update().filter(public_id__in=public_ids)
        found = set(selected.values_list("public_id", flat=True))
        missing = {
            index: [APPLICATION_NOT_FOUND_MESSAGE]
            for index, public_id in enumerate(public_ids)
            if public_id not in found
        }
        if missing:
            raise serializers.ValidationError({"public_ids": missing})
        return selected


class AdminApplicationBulkStatusSerializer(AdminApplicationSelectionSerializer):
    status = serializers.ChoiceField(choices=ApplicationStatus.choices)

    def change_status(self) -> None:
        with transaction.atomic():
            change_status(self.lock_selected(), self.validated_data["status"])


class AdminApplicationCountFilterSerializer(QueryFilterSerializer):
    search = serializers.CharField(
        required=False,
        help_text=(
            "이름, 이메일, 전화번호에서 찾습니다. 띄어 쓴 낱말이 모두 들어 있는 신청입니다. "
            "전화번호는 하이픈 없이 써도 됩니다."
        ),
    )
    course = serializers.SlugRelatedField(
        slug_field="slug",
        label="교육",
        queryset=Course.objects.all(),
        required=False,
        help_text="교육 slug입니다. 비공개이거나 모집이 끝난 교육도 고를 수 있습니다.",
    )
    created_from = serializers.DateField(
        source="created_at__date__gte",
        required=False,
        help_text="이 날짜(Asia/Seoul)부터 접수한 신청입니다. 이 날짜를 포함합니다.",
    )
    created_to = serializers.DateField(
        source="created_at__date__lte",
        required=False,
        help_text="이 날짜(Asia/Seoul)까지 접수한 신청입니다. 이 날짜를 포함합니다.",
    )
    contact_date_from = serializers.DateField(
        source="contact_date__gte",
        required=False,
        help_text="연락 가능 날짜가 이 날짜 이후인 신청입니다. 이 날짜를 포함합니다.",
    )
    contact_date_to = serializers.DateField(
        source="contact_date__lte",
        required=False,
        help_text="연락 가능 날짜가 이 날짜 이전인 신청입니다. 이 날짜를 포함합니다.",
    )

    def applications(self) -> ApplicationQuerySet:
        lookups = dict(self.validated_data)
        terms = lookups.pop("search", "").split()
        ordering = lookups.pop("ordering", None)
        return (
            Application.objects.with_course()
            .filter(search_condition(terms), **lookups)
            .sorted_by(ordering)
        )


class AdminApplicationFilterSerializer(AdminApplicationCountFilterSerializer):
    status = serializers.ChoiceField(
        choices=ApplicationStatus.choices, required=False, help_text="신청 상태입니다."
    )
    ordering = serializers.ChoiceField(
        choices=APPLICATION_ORDERINGS,
        required=False,
        help_text="없으면 최근 접수순입니다. 값이 같은 신청은 최근에 접수한 신청을 먼저 놓습니다.",
    )
