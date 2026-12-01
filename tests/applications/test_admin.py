import datetime as dt
from typing import TYPE_CHECKING

import pytest
from django.contrib.admin.models import DELETION, LogEntry
from django.contrib.auth.models import Permission
from django.urls import reverse
from django.utils import timezone

from applications.models import Application, ApplicationStatus

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.contrib.auth.models import User
    from django.test import Client
    from pytest_django import DjangoAssertNumQueries

    from courses.models import Course

    type ApplicationFactory = Callable[..., Application]

CHANGELIST_URL = reverse("admin:applications_application_changelist")
ADD_URL = reverse("admin:applications_application_add")


def bulk_status_action(
    applications: list[Application], status: ApplicationStatus
) -> dict[str, object]:
    return {
        "action": f"change_status_to_{status.value.lower()}",
        "_selected_action": [str(application.pk) for application in applications],
    }


@pytest.mark.django_db
def test_non_staff_user_is_sent_to_admin_login(
    client: Client, django_user_model: type[User]
) -> None:
    member = django_user_model.objects.create_user(username="member")
    client.force_login(member)

    response = client.get(CHANGELIST_URL)

    assert response.status_code == 302
    assert response["Location"].startswith(reverse("admin:login"))


@pytest.mark.django_db
def test_bulk_status_action_changes_every_selected_application(
    admin_client: Client,
    course: Course,
    make_application: ApplicationFactory,
    application_statuses: Callable[[], dict[str, str]],
) -> None:
    first = make_application(course, "hong@example.com", name="홍길동")
    second = make_application(course, "kim@example.com", name="김철수")
    make_application(course, "lee@example.com", name="이영희")
    before = first.updated_at

    admin_client.post(
        CHANGELIST_URL, bulk_status_action([first, second], ApplicationStatus.COMPLETED)
    )

    assert application_statuses() == {
        "홍길동": "COMPLETED",
        "김철수": "COMPLETED",
        "이영희": "RECEIVED",
    }
    first.refresh_from_db()
    assert first.updated_at > before


@pytest.mark.django_db
def test_view_only_staff_cannot_change_status_in_bulk(
    client: Client,
    django_user_model: type[User],
    course: Course,
    make_application: ApplicationFactory,
    application_statuses: Callable[[], dict[str, str]],
) -> None:
    viewer = django_user_model.objects.create_user(username="viewer", is_staff=True)
    viewer.user_permissions.add(Permission.objects.get(codename="view_application"))
    client.force_login(viewer)
    application = make_application(course, "hong@example.com", name="홍길동")

    client.post(CHANGELIST_URL, bulk_status_action([application], ApplicationStatus.CANCELED))

    assert application_statuses() == {"홍길동": "RECEIVED"}


@pytest.mark.django_db
def test_change_form_saves_status_and_memo_but_keeps_applicant_input(
    admin_client: Client, course: Course, make_application: ApplicationFactory
) -> None:
    application = make_application(course, "hong@example.com", name="홍길동")
    change_url = reverse("admin:applications_application_change", args=[application.pk])

    response = admin_client.post(
        change_url,
        {
            "status": "REVIEWING",
            "admin_memo": "전화 드림",
            "name": "바꾼 이름",
            "phone": "010-9999-9999",
        },
    )

    assert response.status_code == 302
    application.refresh_from_db()
    assert (application.status, application.admin_memo, application.name, application.phone) == (
        "REVIEWING",
        "전화 드림",
        "홍길동",
        "010-1234-5678",
    )
    assert application.admin_memo_updated_at is not None


@pytest.mark.django_db
def test_change_form_without_memo_change_keeps_memo_time_empty(
    admin_client: Client, application: Application
) -> None:
    change_url = reverse("admin:applications_application_change", args=[application.pk])

    admin_client.post(change_url, {"status": "COMPLETED", "admin_memo": ""})

    application.refresh_from_db()
    assert (application.status, application.admin_memo_updated_at) == ("COMPLETED", None)


@pytest.mark.django_db
def test_change_form_with_browser_line_endings_keeps_memo_time(
    admin_client: Client, course: Course, make_application: ApplicationFactory
) -> None:
    saved_at = timezone.now() - dt.timedelta(days=1)
    application = make_application(
        course,
        "hong@example.com",
        admin_memo="오전 부재\n오후 통화",
        admin_memo_updated_at=saved_at,
    )
    change_url = reverse("admin:applications_application_change", args=[application.pk])

    admin_client.post(change_url, {"status": "COMPLETED", "admin_memo": "오전 부재\r\n오후 통화"})

    application.refresh_from_db()
    assert (application.status, application.admin_memo_updated_at) == ("COMPLETED", saved_at)


@pytest.mark.django_db
def test_change_form_keeps_mail_claim_written_while_saving(
    admin_client: Client, application: Application, write_before_save: Callable[..., None]
) -> None:
    claimed_at = timezone.now()
    write_before_save(application, reminder_sent_at=claimed_at)
    change_url = reverse("admin:applications_application_change", args=[application.pk])

    admin_client.post(change_url, {"status": "RECEIVED", "admin_memo": "통화 완료"})

    application.refresh_from_db()
    assert (application.admin_memo, application.reminder_sent_at) == ("통화 완료", claimed_at)


@pytest.mark.django_db
def test_deleted_application_leaves_no_name_or_email_in_admin_log(
    admin_client: Client, course: Course, make_application: ApplicationFactory
) -> None:
    application = make_application(course, "hong@example.com", name="홍길동")
    delete_url = reverse("admin:applications_application_delete", args=[application.pk])

    admin_client.post(delete_url, {"post": "yes"})

    assert not Application.objects.exists()
    assert list(LogEntry.objects.values_list("action_flag", "object_repr", "change_message")) == [
        (DELETION, str(application.public_id), "")
    ]


@pytest.mark.django_db
def test_applications_cannot_be_added_in_admin(admin_client: Client) -> None:
    response = admin_client.get(ADD_URL)

    assert response.status_code == 403


@pytest.mark.django_db
def test_admin_search_finds_application_by_email(
    admin_client: Client, course: Course, make_application: ApplicationFactory
) -> None:
    make_application(course, "hong@example.com", name="홍길동")
    make_application(course, "kim@example.com", name="김철수")

    response = admin_client.get(CHANGELIST_URL, {"q": "hong@"})

    content = response.content.decode()
    assert "홍길동" in content
    assert "김철수" not in content


@pytest.mark.django_db
def test_admin_search_finds_application_by_phone_without_hyphens(
    admin_client: Client, course: Course, make_application: ApplicationFactory
) -> None:
    make_application(course, "hong@example.com", name="홍길동", phone="010-2222-3333")
    make_application(course, "kim@example.com", name="김철수")

    response = admin_client.get(CHANGELIST_URL, {"q": "01022223333"})

    content = response.content.decode()
    assert "홍길동" in content
    assert "김철수" not in content


@pytest.mark.django_db
def test_changelist_query_count_does_not_grow_with_applications(
    admin_client: Client,
    course: Course,
    make_application: ApplicationFactory,
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    for index in range(5):
        make_application(course, f"user{index}@example.com", name=f"신청자{index}")

    with django_assert_num_queries(6):
        admin_client.get(CHANGELIST_URL)
