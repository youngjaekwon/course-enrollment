import datetime as dt
import json
import uuid
import zoneinfo
from typing import TYPE_CHECKING, Any
from unittest.mock import ANY

import pytest
from django.contrib.auth.models import Permission
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from applications.api import ApplicationCreateThrottle
from applications.models import Application

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.contrib.auth.models import User
    from pytest_django import DjangoAssertNumQueries

    from courses.models import Course

    type PayloadFactory = Callable[..., dict[str, object]]

CREATE_URL = reverse("applications:api-create")
ADMIN_LIST_URL = reverse("applications:api-admin-list")
STATUS_COUNTS_URL = reverse("applications:api-admin-status-counts")
BULK_STATUS_URL = reverse("applications:api-admin-bulk-status")
BULK_DELETE_URL = reverse("applications:api-admin-bulk-delete")
BULK_APPLICATION_LIMIT = 100
JSON = "application/json"
WRITE_ONLY_FIELDS = frozenset({"privacy_agreed", "website"})
APPLICATIONS_PER_MINUTE = 10
ALL_FILTERABLE_NAMES = frozenset({"김철수", "이영희", "박민수", "김지민"})
SEOUL = zoneinfo.ZoneInfo("Asia/Seoul")


def expected_response(payload: dict[str, object]) -> dict[str, object]:
    echoed = {key: value for key, value in payload.items() if key not in WRITE_ONLY_FIELDS}
    return {"public_id": ANY, **echoed, "created_at": ANY}


def admin_detail_url(application: Application) -> str:
    return reverse("applications:api-admin-detail", args=[application.public_id])


def listed_names(body: dict[str, Any]) -> list[str]:
    return [each["name"] for each in body["results"]]


def selection(*applications: Application, status: str = "COMPLETED") -> dict[str, object]:
    return {"public_ids": [str(each.public_id) for each in applications], "status": status}


@pytest.fixture
def fifteen_seconds_into_a_minute(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ApplicationCreateThrottle, "timer", staticmethod(lambda: 1_800_000_015.0))


@pytest.fixture
def seoul_today_just_after_midnight(monkeypatch: pytest.MonkeyPatch) -> dt.date:
    just_after_midnight = dt.datetime(2026, 12, 2, 0, 10, tzinfo=SEOUL)
    monkeypatch.setattr(timezone, "now", lambda: just_after_midnight)
    return just_after_midnight.date()


@pytest.fixture
def filterable_applications(
    course: Course,
    make_course: Callable[..., Course],
    make_application: Callable[..., Application],
) -> None:
    java = make_course("자바 입문", is_active=False)
    make_application(
        course,
        "chulsoo@example.com",
        name="김철수",
        phone="010-2222-3333",
        status="RECEIVED",
        contact_date=dt.date(2026, 12, 1),
    )
    make_application(
        course,
        "younghee@example.com",
        name="이영희",
        status="REVIEWING",
        contact_date=dt.date(2026, 12, 2),
    )
    make_application(
        java,
        "minsoo.kim@example.com",
        name="박민수",
        status="REVIEWING",
        contact_date=dt.date(2026, 12, 3),
    )
    make_application(
        java,
        "jimin@example.com",
        name="김지민",
        status="COMPLETED",
        contact_date=dt.date(2026, 12, 1),
    )


@pytest.mark.django_db
def test_application_is_saved_as_received_with_agreement_time(
    client: Client, course: Course, application_payload: PayloadFactory
) -> None:
    payload = application_payload(course)
    requested_at = timezone.now()

    response = client.post(CREATE_URL, payload, content_type=JSON)

    assert response.status_code == 201
    assert response.json() == expected_response(payload)
    application = Application.objects.get(public_id=response.json()["public_id"])
    assert application.status == "RECEIVED"
    assert requested_at <= application.agreed_at <= timezone.now()
    assert dt.datetime.fromisoformat(response.json()["created_at"]) == application.created_at


@pytest.mark.django_db
def test_invalid_fields_are_reported_per_field(
    client: Client, make_course: Callable[..., Course], application_payload: PayloadFactory
) -> None:
    hidden_course = make_course("숨긴 교육", is_active=False)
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
        "privacy_agreed": ["개인정보 수집 및 이용에 동의해야 신청할 수 있습니다."],
    }
    assert not Application.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize("days_before_start", [3, 0], ids=["today", "start-date"])
def test_contact_date_can_be_from_today_through_course_start(
    client: Client,
    make_course: Callable[..., Course],
    application_payload: PayloadFactory,
    days_before_start: int,
) -> None:
    today = timezone.localdate()
    start = today + dt.timedelta(days=3)
    course = make_course(
        "파이썬 입문", recruitment_deadline=today, start_date=start, end_date=start
    )
    contact_date = start - dt.timedelta(days=days_before_start)

    response = client.post(
        CREATE_URL,
        application_payload(course, contact_date=contact_date.isoformat()),
        content_type=JSON,
    )

    assert response.status_code == 201


@pytest.mark.django_db
def test_contact_date_after_course_start_is_rejected_with_start_date(
    client: Client, make_course: Callable[..., Course], application_payload: PayloadFactory
) -> None:
    start = dt.date(2099, 12, 10)
    course = make_course("파이썬 입문", start_date=start, end_date=start)
    day_after_start = start + dt.timedelta(days=1)

    response = client.post(
        CREATE_URL,
        application_payload(course, contact_date=day_after_start.isoformat()),
        content_type=JSON,
    )

    assert response.status_code == 400
    assert response.json() == {
        "contact_date": ["교육 시작일인 2099년 12월 10일(목)까지 선택할 수 있습니다."]
    }
    assert not Application.objects.exists()


@pytest.mark.django_db
def test_course_past_its_deadline_in_seoul_time_is_closed(
    client: Client,
    make_course: Callable[..., Course],
    application_payload: PayloadFactory,
    seoul_today_just_after_midnight: dt.date,
) -> None:
    yesterday = seoul_today_just_after_midnight - dt.timedelta(days=1)
    course = make_course("파이썬 입문", recruitment_deadline=yesterday)

    response = client.post(CREATE_URL, application_payload(course), content_type=JSON)

    assert response.status_code == 400
    assert response.json() == {"course": ["모집이 마감된 교육입니다."]}
    assert not Application.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize("days_left", [0, 1])
def test_course_is_open_until_the_end_of_its_deadline(
    client: Client,
    make_course: Callable[..., Course],
    application_payload: PayloadFactory,
    seoul_today_just_after_midnight: dt.date,
    days_left: int,
) -> None:
    deadline = seoul_today_just_after_midnight + dt.timedelta(days=days_left)
    course = make_course("파이썬 입문", recruitment_deadline=deadline)

    response = client.post(CREATE_URL, application_payload(course), content_type=JSON)

    assert response.status_code == 201


@pytest.mark.django_db
@pytest.mark.parametrize(
    "postal_code",
    ["abcde", "0623", "062361", "\uff10\uff16\uff12\uff13\uff16"],
    ids=["letters", "four-digits", "six-digits", "fullwidth-digits"],
)
def test_postal_code_must_be_five_digits(
    client: Client, course: Course, application_payload: PayloadFactory, postal_code: str
) -> None:
    payload = application_payload(course, postal_code=postal_code)

    response = client.post(CREATE_URL, payload, content_type=JSON)

    assert response.status_code == 400
    assert response.json() == {"postal_code": ["우편번호는 숫자 5자리여야 합니다."]}
    assert not Application.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("phone", "saved"),
    [
        ("01012345678", "010-1234-5678"),
        ("010-1234-5678", "010-1234-5678"),
        ("0111234567", "011-123-4567"),
        ("021234567", "02-123-4567"),
        ("02-1234-5678", "02-1234-5678"),
        ("0311234567", "031-123-4567"),
        ("07012345678", "070-1234-5678"),
    ],
)
def test_phone_is_saved_with_hyphens(
    client: Client, course: Course, application_payload: PayloadFactory, phone: str, saved: str
) -> None:
    response = client.post(CREATE_URL, application_payload(course, phone=phone), content_type=JSON)

    assert response.status_code == 201
    assert response.json()["phone"] == saved
    assert Application.objects.get().phone == saved


@pytest.mark.django_db
@pytest.mark.parametrize(
    "phone",
    [
        "",
        "1012345678",
        "010-1234-567",
        "010-12-345678",
        "010 1234 5678",
        "+82-10-1234-5678",
        "0101234567890",
        "\uff10\uff11\uff10\uff11\uff12\uff13\uff14\uff15\uff16\uff17\uff18",
    ],
    ids=[
        "blank",
        "no-leading-zero",
        "short-last-part",
        "hyphen-in-wrong-place",
        "spaces",
        "country-code",
        "too-long",
        "fullwidth-digits",
    ],
)
def test_phone_must_be_korean_number(
    client: Client, course: Course, application_payload: PayloadFactory, phone: str
) -> None:
    response = client.post(CREATE_URL, application_payload(course, phone=phone), content_type=JSON)

    assert response.status_code == 400
    assert response.json() == {"phone": [ANY]}
    assert not Application.objects.exists()


@pytest.mark.django_db
def test_invalid_phone_message_shows_format(
    client: Client, course: Course, application_payload: PayloadFactory
) -> None:
    payload = application_payload(course, phone="010-1234")

    response = client.post(CREATE_URL, payload, content_type=JSON)

    assert response.json() == {"phone": ["전화번호는 010-1234-5678 형식이어야 합니다."]}


@pytest.mark.django_db
def test_duplicate_application_is_rejected_on_email_field_regardless_of_case(
    client: Client, course: Course, application_payload: PayloadFactory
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
    client: Client, course: Course, application_payload: PayloadFactory
) -> None:
    payload = application_payload(course, website="https://spam.example")
    requested_at = timezone.now()

    response = client.post(CREATE_URL, payload, content_type=JSON)

    assert response.status_code == 201
    assert response.json() == expected_response(payload)
    assert (
        requested_at <= dt.datetime.fromisoformat(response.json()["created_at"]) <= timezone.now()
    )
    assert not Application.objects.exists()


@pytest.mark.django_db
def test_only_saved_applications_are_counted(
    client: Client,
    course: Course,
    application_payload: PayloadFactory,
    counter_total: Callable[..., int],
) -> None:
    before = counter_total("applications.created")

    client.post(CREATE_URL, application_payload(course), content_type=JSON)
    client.post(CREATE_URL, application_payload(course), content_type=JSON)
    client.post(
        CREATE_URL, application_payload(course, website="https://spam.example"), content_type=JSON
    )

    assert counter_total("applications.created") == before + 1


@pytest.mark.usefixtures("fifteen_seconds_into_a_minute")
def test_requests_over_rate_limit_are_rejected_until_the_minute_ends(client: Client) -> None:
    allowed = [
        client.post(CREATE_URL, {}, content_type=JSON) for _ in range(APPLICATIONS_PER_MINUTE)
    ]

    response = client.post(CREATE_URL, {}, content_type=JSON)

    assert {each.status_code for each in allowed} == {400}
    assert response.status_code == 429
    assert response["Retry-After"] == "45"


@pytest.mark.usefixtures("fifteen_seconds_into_a_minute")
def test_rate_limit_of_one_client_does_not_block_another(client: Client) -> None:
    for _ in range(APPLICATIONS_PER_MINUTE):
        client.post(CREATE_URL, {}, content_type=JSON, REMOTE_ADDR="203.0.113.1")

    other = client.post(CREATE_URL, {}, content_type=JSON, REMOTE_ADDR="203.0.113.2")
    same = client.post(CREATE_URL, {}, content_type=JSON, REMOTE_ADDR="203.0.113.1")

    assert (other.status_code, same.status_code) == (400, 429)


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("method", "url"),
    [
        ("GET", ADMIN_LIST_URL),
        ("PATCH", None),
        ("DELETE", None),
        ("GET", STATUS_COUNTS_URL),
        ("POST", BULK_STATUS_URL),
        ("POST", BULK_DELETE_URL),
    ],
    ids=["list", "update", "delete", "status-counts", "bulk-status", "bulk-delete"],
)
def test_anonymous_user_must_log_in_and_non_staff_user_is_forbidden_from_admin_api(
    client: Client,
    django_user_model: type[User],
    application: Application,
    method: str,
    url: str | None,
) -> None:
    url = url or admin_detail_url(application)
    body = json.dumps(selection(application))

    anonymous = client.generic(method, url, body, content_type=JSON)
    client.force_login(django_user_model.objects.create_user("member"))
    member = client.generic(method, url, body, content_type=JSON)

    assert (anonymous.status_code, anonymous.headers["WWW-Authenticate"]) == (401, "Session")
    assert member.status_code == 403
    assert Application.objects.filter(pk=application.pk, status="RECEIVED").exists()


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("endpoint", "required_permission"),
    [
        (("GET", ADMIN_LIST_URL), "view_application"),
        (("PATCH", None), "change_application"),
        (("DELETE", None), "delete_application"),
        (("GET", STATUS_COUNTS_URL), "view_application"),
        (("POST", BULK_STATUS_URL), "change_application"),
        (("POST", BULK_DELETE_URL), "delete_application"),
    ],
    ids=["list", "update", "delete", "status-counts", "bulk-status", "bulk-delete"],
)
def test_staff_without_required_model_permission_cannot_use_admin_api(
    staff_client: Client,
    staff_user: User,
    application: Application,
    endpoint: tuple[str, str | None],
    required_permission: str,
) -> None:
    method, url = endpoint
    staff_user.user_permissions.remove(Permission.objects.get(codename=required_permission))

    response = staff_client.generic(
        method,
        url or admin_detail_url(application),
        json.dumps(selection(application)),
        content_type=JSON,
    )

    assert response.status_code == 403
    assert Application.objects.filter(pk=application.pk, status="RECEIVED").exists()


@pytest.mark.django_db
def test_staff_change_without_csrf_token_is_rejected(
    staff_user: User, application: Application
) -> None:
    client = Client(enforce_csrf_checks=True)
    client.force_login(staff_user)

    response = client.patch(
        admin_detail_url(application), {"status": "COMPLETED"}, content_type=JSON
    )

    assert response.status_code == 403
    assert "CSRF" in response.json()["detail"]
    application.refresh_from_db()
    assert application.status == "RECEIVED"


@pytest.mark.django_db
def test_staff_sees_application_with_course_and_memo(
    staff_client: Client, course: Course, make_application: Callable[..., Application]
) -> None:
    application = make_application(course, "hong@example.com", admin_memo="오후 통화 희망")

    response = staff_client.get(ADMIN_LIST_URL)

    assert response.status_code == 200
    assert response.json()["results"] == [
        {
            "public_id": str(application.public_id),
            "course": "파이썬-입문",
            "course_title": "파이썬 입문",
            "name": "홍길동",
            "phone": "010-1234-5678",
            "email": "hong@example.com",
            "postal_code": "06236",
            "address": "서울특별시 강남구 테헤란로 152",
            "address_detail": "",
            "contact_date": "2026-12-15",
            "status": "RECEIVED",
            "admin_memo": "오후 통화 희망",
            "admin_memo_updated_at": None,
            "agreed_at": ANY,
            "confirmation_sent_at": None,
            "confirmation_failed_at": None,
            "reminder_sent_at": None,
            "reminder_failed_at": None,
            "created_at": ANY,
        }
    ]


@pytest.mark.django_db
@pytest.mark.usefixtures("filterable_applications")
@pytest.mark.parametrize(
    ("query", "expected_names"),
    [
        ({}, ALL_FILTERABLE_NAMES),
        ({"status": "REVIEWING"}, {"이영희", "박민수"}),
        ({"course": "자바-입문"}, {"박민수", "김지민"}),
        ({"contact_date_from": "2026-12-02"}, {"이영희", "박민수"}),
        ({"contact_date_to": "2026-12-01"}, {"김철수", "김지민"}),
        ({"search": "김"}, {"김철수", "김지민"}),
        ({"search": "KIM"}, {"박민수"}),
        ({"search": "2222-3333"}, {"김철수"}),
        ({"search": "01022223333"}, {"김철수"}),
        ({"search": "김 chulsoo"}, {"김철수"}),
        ({"status": "REVIEWING", "course": "파이썬-입문"}, {"이영희"}),
        (
            {
                "course": "자바-입문",
                "contact_date_from": "2026-12-02",
                "contact_date_to": "2026-12-03",
            },
            {"박민수"},
        ),
        ({"search": "김", "course": "자바-입문"}, {"김지민"}),
        ({"search": "김", "status": "REVIEWING"}, set()),
        (
            {"status": "", "course": "", "contact_date_from": "", "search": " ", "ordering": ""},
            ALL_FILTERABLE_NAMES,
        ),
    ],
)
def test_staff_can_combine_filters_and_search(
    staff_client: Client, query: dict[str, str], expected_names: set[str]
) -> None:
    response = staff_client.get(ADMIN_LIST_URL, query)

    assert response.status_code == 200
    assert set(listed_names(response.json())) == expected_names
    assert response.json()["count"] == len(expected_names)


@pytest.mark.django_db
@pytest.mark.usefixtures("filterable_applications")
@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ({}, {"total": 4, "RECEIVED": 1, "REVIEWING": 2, "COMPLETED": 1, "CANCELED": 0}),
        (
            {"ordering": "name"},
            {"total": 4, "RECEIVED": 1, "REVIEWING": 2, "COMPLETED": 1, "CANCELED": 0},
        ),
        (
            {"course": "자바-입문", "status": "COMPLETED", "ordering": "name"},
            {"total": 2, "RECEIVED": 0, "REVIEWING": 1, "COMPLETED": 1, "CANCELED": 0},
        ),
        (
            {"search": "김"},
            {"total": 2, "RECEIVED": 1, "REVIEWING": 0, "COMPLETED": 1, "CANCELED": 0},
        ),
    ],
)
def test_status_counts_apply_list_conditions_except_status(
    staff_client: Client, query: dict[str, str], expected: dict[str, int]
) -> None:
    response = staff_client.get(STATUS_COUNTS_URL, query)

    assert response.status_code == 200
    assert response.json() == expected


@pytest.mark.django_db
@pytest.mark.parametrize(("page_size", "listed"), [("", 20), ("20", 20), ("50", 50)])
def test_admin_list_shows_twenty_or_fifty_per_page(
    staff_client: Client,
    course: Course,
    make_application: Callable[..., Application],
    page_size: str,
    listed: int,
) -> None:
    for index in range(51):
        make_application(course, f"{index}@example.com")

    response = staff_client.get(ADMIN_LIST_URL, {"page_size": page_size})

    assert response.status_code == 200
    assert len(response.json()["results"]) == listed


@pytest.mark.django_db
@pytest.mark.parametrize("page_size", ["30", "0", "100", "abc"])
def test_admin_list_rejects_other_page_sizes(staff_client: Client, page_size: str) -> None:
    response = staff_client.get(ADMIN_LIST_URL, {"page_size": page_size})

    assert response.status_code == 400
    assert response.json() == {"page_size": ["페이지 크기는 20, 50 중 하나여야 합니다."]}


@pytest.mark.django_db
def test_created_period_includes_both_end_dates_in_seoul_time(
    staff_client: Client, course: Course, make_application: Callable[..., Application]
) -> None:
    created_times = {
        "전날 밤": dt.datetime(2026, 11, 29, 23, 59, tzinfo=SEOUL),
        "첫날 자정": dt.datetime(2026, 11, 30, 0, 0, tzinfo=SEOUL),
        "마지막 날 밤": dt.datetime(2026, 12, 1, 23, 59, tzinfo=SEOUL),
        "다음 날 새벽": dt.datetime(2026, 12, 2, 0, 10, tzinfo=SEOUL),
    }
    for index, (name, created_at) in enumerate(created_times.items()):
        applied = make_application(course, f"{index}@example.com", name=name)
        Application.objects.filter(pk=applied.pk).update(created_at=created_at)

    response = staff_client.get(
        ADMIN_LIST_URL, {"created_from": "2026-11-30", "created_to": "2026-12-01"}
    )

    assert set(listed_names(response.json())) == {"첫날 자정", "마지막 날 밤"}


@pytest.mark.django_db
def test_invalid_filter_values_are_reported_per_parameter(staff_client: Client) -> None:
    query = {
        "status": "DONE",
        "course": "없는-교육",
        "created_to": "어제",
        "contact_date_from": "12월 1일",
        "ordering": "status",
    }

    response = staff_client.get(ADMIN_LIST_URL, query)

    assert response.status_code == 400
    assert set(response.json()) == {
        "status",
        "course",
        "created_to",
        "contact_date_from",
        "ordering",
    }


@pytest.mark.django_db
@pytest.mark.usefixtures("filterable_applications")
@pytest.mark.parametrize(
    ("query", "expected_names"),
    [
        ({}, ["김지민", "박민수", "이영희", "김철수"]),
        ({"ordering": "contact_date"}, ["김지민", "김철수", "이영희", "박민수"]),
        ({"ordering": "-contact_date"}, ["박민수", "이영희", "김지민", "김철수"]),
    ],
)
def test_applications_are_sorted_with_newest_first_among_ties(
    staff_client: Client, query: dict[str, str], expected_names: list[str]
) -> None:
    response = staff_client.get(ADMIN_LIST_URL, query)

    assert listed_names(response.json()) == expected_names


@pytest.mark.django_db
def test_list_query_count_does_not_grow_with_applications(
    staff_client: Client,
    course: Course,
    make_application: Callable[..., Application],
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    for email in ("a@example.com", "b@example.com", "c@example.com"):
        make_application(course, email)

    with django_assert_num_queries(6):
        response = staff_client.get(ADMIN_LIST_URL)

    assert response.json()["count"] == 3


@pytest.mark.django_db
def test_staff_can_change_only_status_and_memo(
    staff_client: Client, application: Application
) -> None:
    payload = {"status": "COMPLETED", "admin_memo": "통화 완료", "name": "김철수"}
    expected = ("COMPLETED", "통화 완료", "홍길동")

    response = staff_client.patch(admin_detail_url(application), payload, content_type=JSON)

    assert response.status_code == 200
    body = response.json()
    assert (body["status"], body["admin_memo"], body["name"]) == expected
    application.refresh_from_db()
    assert (application.status, application.admin_memo, application.name) == expected


@pytest.mark.django_db
def test_only_memo_change_records_memo_time(staff_client: Client, application: Application) -> None:
    url = admin_detail_url(application)

    status_only = staff_client.patch(url, {"status": "REVIEWING"}, content_type=JSON)
    before_memo = timezone.now()
    memo_changed = staff_client.patch(url, {"admin_memo": "오후 통화 희망"}, content_type=JSON)
    same_memo = staff_client.patch(
        url, {"status": "COMPLETED", "admin_memo": "오후 통화 희망"}, content_type=JSON
    )

    assert status_only.json()["admin_memo_updated_at"] is None
    memo_time = dt.datetime.fromisoformat(memo_changed.json()["admin_memo_updated_at"])
    assert before_memo <= memo_time <= timezone.now()
    assert same_memo.json()["admin_memo_updated_at"] == memo_changed.json()["admin_memo_updated_at"]


@pytest.mark.django_db
def test_memo_save_keeps_mail_claim_and_status_written_while_saving(
    staff_client: Client, application: Application, write_before_save: Callable[..., None]
) -> None:
    claimed_at = timezone.now()
    write_before_save(application, reminder_sent_at=claimed_at, status="CANCELED")

    staff_client.patch(
        admin_detail_url(application), {"admin_memo": "통화 완료"}, content_type=JSON
    )

    application.refresh_from_db()
    assert (application.admin_memo, application.status, application.reminder_sent_at) == (
        "통화 완료",
        "CANCELED",
        claimed_at,
    )


@pytest.mark.django_db
def test_unknown_status_is_rejected(staff_client: Client, application: Application) -> None:
    response = staff_client.patch(
        admin_detail_url(application), {"status": "DONE"}, content_type=JSON
    )

    assert response.status_code == 400
    assert set(response.json()) == {"status"}
    application.refresh_from_db()
    assert application.status == "RECEIVED"


@pytest.mark.django_db
def test_staff_can_delete_application(staff_client: Client, application: Application) -> None:
    response = staff_client.delete(admin_detail_url(application))

    assert response.status_code == 204
    assert not Application.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_unknown_application_is_not_found(staff_client: Client, method: str) -> None:
    url = reverse("applications:api-admin-detail", args=[uuid.uuid7()])

    response = staff_client.generic(method, url, "{}", content_type=JSON)

    assert response.status_code == 404


@pytest.mark.django_db
def test_bulk_status_change_changes_only_selected_applications(
    staff_client: Client,
    course: Course,
    make_application: Callable[..., Application],
    application_statuses: Callable[[], dict[str, str]],
) -> None:
    first, second, _ = (
        make_application(course, f"{name}@example.com", name=name) for name in ("가", "나", "다")
    )

    response = staff_client.post(BULK_STATUS_URL, selection(first, second), content_type=JSON)

    assert response.status_code == 204
    assert application_statuses() == {"가": "COMPLETED", "나": "COMPLETED", "다": "RECEIVED"}


@pytest.mark.django_db
def test_bulk_delete_removes_only_selected_applications(
    staff_client: Client,
    course: Course,
    make_application: Callable[..., Application],
    application_statuses: Callable[[], dict[str, str]],
) -> None:
    first, second, _ = (
        make_application(course, f"{name}@example.com", name=name) for name in ("가", "나", "다")
    )

    response = staff_client.post(BULK_DELETE_URL, selection(first, second), content_type=JSON)

    assert response.status_code == 204
    assert application_statuses() == {"다": "RECEIVED"}


@pytest.mark.django_db
@pytest.mark.parametrize("url", [BULK_STATUS_URL, BULK_DELETE_URL], ids=["status", "delete"])
def test_bulk_request_with_missing_application_changes_nothing(
    staff_client: Client,
    application: Application,
    url: str,
    application_statuses: Callable[[], dict[str, str]],
) -> None:
    payload = selection(application)
    payload["public_ids"] = [str(application.public_id), str(uuid.uuid7())]

    response = staff_client.post(url, payload, content_type=JSON)

    assert response.status_code == 400
    assert response.json() == {"public_ids": {"1": ["없는 신청입니다."]}}
    assert application_statuses() == {"홍길동": "RECEIVED"}


@pytest.mark.django_db
@pytest.mark.parametrize("url", [BULK_STATUS_URL, BULK_DELETE_URL], ids=["status", "delete"])
@pytest.mark.parametrize("count", [0, BULK_APPLICATION_LIMIT + 1], ids=["none", "over-limit"])
def test_bulk_request_with_none_or_too_many_changes_nothing(
    staff_client: Client,
    course: Course,
    make_application: Callable[..., Application],
    url: str,
    count: int,
) -> None:
    applications = [
        make_application(course, f"{index}@example.com", name=str(index)) for index in range(count)
    ]

    response = staff_client.post(url, selection(*applications), content_type=JSON)

    assert response.status_code == 400
    assert set(response.json()) == {"public_ids"}
    assert Application.objects.filter(status="RECEIVED").count() == count
