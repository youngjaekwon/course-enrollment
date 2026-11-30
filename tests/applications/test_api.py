import datetime as dt
from typing import TYPE_CHECKING
from unittest.mock import ANY

import pytest
from django.urls import reverse
from django.utils import timezone

from applications.models import Application
from courses.models import Course

if TYPE_CHECKING:
    from django.test import Client

CREATE_URL = reverse("applications:api-create")
JSON = "application/json"
WRITE_ONLY_FIELDS = frozenset({"privacy_agreed", "website"})
APPLICATIONS_PER_MINUTE = 10


def application_payload(course: Course, **overrides: object) -> dict[str, object]:
    return {
        "course": course.slug,
        "name": "홍길동",
        "email": "hong@example.com",
        "postal_code": "06236",
        "address": "서울특별시 강남구 테헤란로 152",
        "address_detail": "5층",
        "contact_date": timezone.localdate().isoformat(),
        "privacy_agreed": True,
        **overrides,
    }


def expected_response(payload: dict[str, object]) -> dict[str, object]:
    echoed = {key: value for key, value in payload.items() if key not in WRITE_ONLY_FIELDS}
    return {"public_id": ANY, **echoed}


@pytest.mark.django_db
def test_application_is_saved_as_received_with_agreement_time(
    client: Client, course: Course
) -> None:
    payload = application_payload(course)
    requested_at = timezone.now()

    response = client.post(CREATE_URL, payload, content_type=JSON)

    assert response.status_code == 201
    assert response.json() == expected_response(payload)
    application = Application.objects.get(public_id=response.json()["public_id"])
    assert application.status == "RECEIVED"
    assert requested_at <= application.agreed_at <= timezone.now()


@pytest.mark.django_db
def test_invalid_fields_are_reported_per_field(client: Client) -> None:
    hidden_course = Course.objects.create(
        title="숨긴 교육", summary="요약", description="설명", is_active=False
    )
    yesterday = timezone.localdate() - dt.timedelta(days=1)
    payload = application_payload(
        hidden_course,
        email="not-an-email",
        contact_date=yesterday.isoformat(),
        privacy_agreed=False,
    )

    response = client.post(CREATE_URL, payload, content_type=JSON)

    assert response.status_code == 400
    assert response.json() == {
        "course": ["신청할 수 없는 교육입니다."],
        "email": [ANY],
        "contact_date": ["지난 날짜는 선택할 수 없습니다."],
        "privacy_agreed": ["개인정보 수집·이용에 동의해야 신청할 수 있습니다."],
    }
    assert not Application.objects.exists()


@pytest.mark.django_db
def test_duplicate_application_is_rejected_on_email_field_regardless_of_case(
    client: Client, course: Course
) -> None:
    client.post(CREATE_URL, application_payload(course), content_type=JSON)

    response = client.post(
        CREATE_URL, application_payload(course, email="HONG@Example.com"), content_type=JSON
    )

    assert response.status_code == 400
    assert response.json() == {"email": ["이 교육에 이미 신청한 이메일입니다."]}
    assert Application.objects.count() == 1


@pytest.mark.django_db
def test_filled_honeypot_is_answered_like_success_but_not_saved(
    client: Client, course: Course
) -> None:
    payload = application_payload(course, website="https://spam.example")

    response = client.post(CREATE_URL, payload, content_type=JSON)

    assert response.status_code == 201
    assert response.json() == expected_response(payload)
    assert not Application.objects.exists()


def test_requests_over_rate_limit_are_rejected(client: Client) -> None:
    allowed = [
        client.post(CREATE_URL, {}, content_type=JSON) for _ in range(APPLICATIONS_PER_MINUTE)
    ]

    response = client.post(CREATE_URL, {}, content_type=JSON)

    assert {each.status_code for each in allowed} == {400}
    assert response.status_code == 429
