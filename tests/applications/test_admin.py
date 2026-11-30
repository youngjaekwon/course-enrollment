from typing import TYPE_CHECKING

import pytest
from django.contrib.auth.models import Permission
from django.urls import reverse
from django.utils import timezone

from applications.models import Application, ApplicationStatus

if TYPE_CHECKING:
    from django.contrib.auth.models import User
    from django.test import Client
    from pytest_django import DjangoAssertNumQueries

    from courses.models import Course

CHANGELIST_URL = reverse("admin:applications_application_changelist")
ADD_URL = reverse("admin:applications_application_add")


def create_application(course: Course, name: str, email: str) -> Application:
    return Application.objects.create(
        course=course,
        name=name,
        email=email,
        postal_code="06236",
        address="서울특별시 강남구 테헤란로 152",
        contact_date=timezone.localdate(),
        agreed_at=timezone.now(),
    )


def bulk_status_action(applications: list[Application], status: ApplicationStatus) -> dict[str, object]:
    return {
        "action": f"change_status_to_{status.value.lower()}",
        "_selected_action": [str(application.pk) for application in applications],
    }


def statuses() -> dict[str, str]:
    return dict(Application.objects.values_list("name", "status"))


@pytest.mark.django_db
def test_non_staff_user_is_sent_to_admin_login(
    client: Client, django_user_model: type[User]
) -> None:
    member = django_user_model.objects.create_user(username="member", password="password")
    client.force_login(member)

    response = client.get(CHANGELIST_URL)

    assert response.status_code == 302
    assert response["Location"].startswith(reverse("admin:login"))


@pytest.mark.django_db
def test_bulk_status_action_changes_every_selected_application(
    admin_client: Client, course: Course
) -> None:
    first = create_application(course, "홍길동", "hong@example.com")
    second = create_application(course, "김철수", "kim@example.com")
    create_application(course, "이영희", "lee@example.com")
    before = first.updated_at

    admin_client.post(CHANGELIST_URL, bulk_status_action([first, second], ApplicationStatus.COMPLETED))

    assert statuses() == {"홍길동": "COMPLETED", "김철수": "COMPLETED", "이영희": "RECEIVED"}
    first.refresh_from_db()
    assert first.updated_at > before


@pytest.mark.django_db
def test_view_only_staff_cannot_change_status_in_bulk(
    client: Client, django_user_model: type[User], course: Course
) -> None:
    viewer = django_user_model.objects.create_user(username="viewer", is_staff=True)
    viewer.user_permissions.add(Permission.objects.get(codename="view_application"))
    client.force_login(viewer)
    application = create_application(course, "홍길동", "hong@example.com")

    client.post(CHANGELIST_URL, bulk_status_action([application], ApplicationStatus.CANCELED))

    assert statuses() == {"홍길동": "RECEIVED"}


@pytest.mark.django_db
def test_change_form_saves_status_and_memo_but_keeps_applicant_input(
    admin_client: Client, course: Course
) -> None:
    application = create_application(course, "홍길동", "hong@example.com")
    change_url = reverse("admin:applications_application_change", args=[application.pk])

    response = admin_client.post(
        change_url, {"status": "REVIEWING", "admin_memo": "전화 드림", "name": "바꾼 이름"}
    )

    assert response.status_code == 302
    application.refresh_from_db()
    assert (application.status, application.admin_memo, application.name) == (
        "REVIEWING",
        "전화 드림",
        "홍길동",
    )


@pytest.mark.django_db
def test_applications_cannot_be_added_in_admin(admin_client: Client) -> None:
    response = admin_client.get(ADD_URL)

    assert response.status_code == 403


@pytest.mark.django_db
def test_admin_search_finds_application_by_email(admin_client: Client, course: Course) -> None:
    create_application(course, "홍길동", "hong@example.com")
    create_application(course, "김철수", "kim@example.com")

    response = admin_client.get(CHANGELIST_URL, {"q": "hong@"})

    content = response.content.decode()
    assert "홍길동" in content
    assert "김철수" not in content


@pytest.mark.django_db
def test_changelist_query_count_does_not_grow_with_applications(
    admin_client: Client, course: Course, django_assert_num_queries: DjangoAssertNumQueries
) -> None:
    for index in range(5):
        create_application(course, f"신청자{index}", f"user{index}@example.com")

    with django_assert_num_queries(6):
        admin_client.get(CHANGELIST_URL)
