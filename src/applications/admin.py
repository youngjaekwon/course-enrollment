from typing import TYPE_CHECKING, Any, override

from django.contrib import admin
from django.utils import timezone

from applications.models import Application, ApplicationStatus

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.db.models import QuerySet
    from django.http import HttpRequest

    type StatusAction = Callable[
        [admin.ModelAdmin[Application], HttpRequest, QuerySet[Application]], None
    ]


def change_status_action(status: ApplicationStatus) -> StatusAction:
    @admin.action(permissions=("change",), description=f"선택한 신청을 '{status.label}'(으)로 변경")
    def change_status(
        modeladmin: admin.ModelAdmin[Application],
        request: HttpRequest,
        queryset: QuerySet[Application],
    ) -> None:
        changed = queryset.update(status=status, updated_at=timezone.now())
        modeladmin.message_user(request, f"신청 {changed}건을 '{status.label}'(으)로 바꿨습니다.")

    change_status.__name__ = f"change_status_to_{status.value.lower()}"
    return change_status


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin[Application]):
    list_display = ("course", "name", "email", "contact_date", "status", "created_at")
    list_filter = ("status", "course", "contact_date")
    search_fields = ("name", "email")
    actions = tuple(change_status_action(status) for status in ApplicationStatus)
    readonly_fields = (
        "public_id",
        "course",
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
        "reminder_sent_at",
        "created_at",
        "updated_at",
    )
    fields = (*readonly_fields, "status", "admin_memo")

    @override
    def save_model(self, request: HttpRequest, obj: Application, form: Any, change: bool) -> None:
        if "admin_memo" in form.changed_data:
            obj.admin_memo_updated_at = timezone.now()
        super().save_model(request, obj, form, change)

    @override
    def has_add_permission(self, request: HttpRequest) -> bool:
        return False
