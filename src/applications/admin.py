from typing import TYPE_CHECKING, Any, override

from django.contrib import admin

from applications.models import (
    Application,
    ApplicationStatus,
    change_status,
    save_edits,
    search_condition,
    toward,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.db.models import QuerySet
    from django.http import HttpRequest

    type StatusAction = Callable[
        [admin.ModelAdmin[Application], HttpRequest, QuerySet[Application]], None
    ]


def change_status_action(status: ApplicationStatus) -> StatusAction:
    @admin.action(permissions=("change",), description=f"선택한 신청을 {toward(status.label)} 변경")
    def action(
        modeladmin: admin.ModelAdmin[Application],
        request: HttpRequest,
        queryset: QuerySet[Application],
    ) -> None:
        changed = change_status(queryset, status)
        modeladmin.message_user(request, f"신청 {changed}건을 {toward(status.label)} 바꿨습니다.")

    action.__name__ = f"change_status_to_{status.value.lower()}"
    return action


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin[Application]):
    list_display = ("course", "name", "email", "contact_date", "status", "created_at")
    list_filter = (
        "status",
        "course",
        "contact_date",
        "confirmation_failed_at",
        "reminder_failed_at",
    )
    search_fields = ("name", "email", "phone")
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
        "confirmation_failed_at",
        "reminder_sent_at",
        "reminder_failed_at",
        "created_at",
        "updated_at",
    )
    fields = (*readonly_fields, "status", "admin_memo")

    @override
    def save_model(self, request: HttpRequest, obj: Application, form: Any, change: bool) -> None:
        save_edits(obj, form.initial)

    @override
    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    @override
    def get_search_results(
        self, request: HttpRequest, queryset: QuerySet[Application], search_term: str
    ) -> tuple[QuerySet[Application], bool]:
        return queryset.filter(search_condition(search_term.split())), False
