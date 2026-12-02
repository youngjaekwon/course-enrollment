import datetime as dt
from typing import TYPE_CHECKING

import pytest
from django.core.mail import EmailMultiAlternatives
from django.utils import timezone
from django.utils.encoding import iri_to_uri
from django_celery_beat.models import PeriodicTask
from structlog.contextvars import merge_contextvars
from structlog.testing import capture_logs

from applications.models import Application, ApplicationStatus
from notifications.tasks import (
    resend_unsent_confirmation_mails,
    send_confirmation_mail,
    send_due_reminder_mails,
    send_reminder_mail,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.core.mail import EmailMessage
    from pytest_django.fixtures import Settings

    from courses.models import Course

SEOUL_8AM_IN_UTC = dt.datetime(2026, 11, 30, 23, 0, tzinfo=dt.UTC)
CONTACT_DAY_IN_SEOUL = dt.date(2026, 12, 1)
SUBMITTED_AT = dt.datetime(2026, 12, 1, 5, 5, tzinfo=dt.UTC)


def html_body(mail: EmailMessage) -> str:
    assert isinstance(mail, EmailMultiAlternatives)
    [(html, mimetype)] = mail.alternatives
    assert mimetype == "text/html"
    return str(html)


@pytest.fixture
def seoul_8am(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(timezone, "now", lambda: SEOUL_8AM_IN_UTC)


@pytest.mark.django_db
def test_confirmation_mail_logs_claim_and_send_with_application_id(
    application: Application,
) -> None:
    with capture_logs(processors=[merge_contextvars]) as logs:
        send_confirmation_mail.delay(application.pk)

    events = [(log["event"], log.get("application_id"), log.get("mail")) for log in logs]
    assert ("mail_claimed", application.pk, "confirmation") in events
    assert ("mail_sent", application.pk, "confirmation") in events


@pytest.mark.django_db
def test_confirmation_mail_summarizes_application_and_how_to_change_it(
    course: Course,
    make_application: Callable[..., Application],
    mailoutbox: list[EmailMessage],
    settings: Settings,
) -> None:
    settings.SITE_URL = "https://academy.example"
    application = make_application(course, "hong@example.com", address_detail="3층")
    Application.objects.filter(pk=application.pk).update(created_at=SUBMITTED_AT)
    course_url = iri_to_uri(f"https://academy.example/courses/{course.slug}/")

    send_confirmation_mail.delay(application.pk)

    [mail] = mailoutbox
    html = html_body(mail)
    assert mail.subject == "[파이썬 입문] 신청이 접수되었습니다"
    assert mail.from_email.startswith("아카데미 <")
    for body in (mail.body, html):
        assert "010-1234-5678" in body
        assert "(06236) 서울특별시 강남구 테헤란로 152, 3층" in body
        assert "2026년 12월 15일(화)" in body
        assert "2026년 12월 1일(화) 14:05" in body
        assert settings.CONTACT_EMAIL in body
        assert settings.CONTACT_PHONE in body
    assert f"교육 소개 보기: {course_url}\n" in mail.body
    assert f'href="{course_url}"' in html


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("contact_date", "promises_reminder"),
    [(CONTACT_DAY_IN_SEOUL, False), (CONTACT_DAY_IN_SEOUL + dt.timedelta(days=1), True)],
)
def test_confirmation_mail_promises_reminder_only_when_contact_date_is_after_submission_day(
    course: Course,
    make_application: Callable[..., Application],
    mailoutbox: list[EmailMessage],
    contact_date: dt.date,
    *,
    promises_reminder: bool,
) -> None:
    application = make_application(course, "hong@example.com", contact_date=contact_date)
    Application.objects.filter(pk=application.pk).update(created_at=SUBMITTED_AT)

    send_confirmation_mail.delay(application.pk)

    [mail] = mailoutbox
    for body in (mail.body, html_body(mail)):
        assert ("안내 메일을 한 번 더 보내 드립니다." in body) is promises_reminder
        assert "연락 가능 날짜에 담당자가 신청서에 적으신 전화번호로 연락드립니다." in body


@pytest.mark.django_db
def test_confirmation_mail_html_escapes_applicant_input(
    course: Course, make_application: Callable[..., Application], mailoutbox: list[EmailMessage]
) -> None:
    application = make_application(course, "hong@example.com", name="<b>홍길동</b>")

    send_confirmation_mail.delay(application.pk)

    html = html_body(mailoutbox[0])
    assert "&lt;b&gt;홍길동&lt;/b&gt;" in html
    assert "<b>홍길동" not in html


@pytest.mark.django_db
def test_confirmation_is_not_sent_once_application_is_canceled(
    course: Course, make_application: Callable[..., Application], mailoutbox: list[EmailMessage]
) -> None:
    canceled = make_application(course, "hong@example.com", status=ApplicationStatus.CANCELED)

    send_confirmation_mail.delay(canceled.pk)

    assert mailoutbox == []


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("age", "resent"),
    [
        (dt.timedelta(minutes=10), False),
        (dt.timedelta(minutes=31), True),
        (dt.timedelta(days=2), False),
    ],
    ids=["still-retrying", "unsent", "given-up"],
)
def test_resend_scan_resends_unsent_mail_between_grace_period_and_give_up(
    application: Application, mailoutbox: list[EmailMessage], age: dt.timedelta, *, resent: bool
) -> None:
    Application.objects.filter(pk=application.pk).update(created_at=timezone.now() - age)

    resend_unsent_confirmation_mails.delay()

    assert len(mailoutbox) == int(resent)


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("code", "attempts"), [(550, 1), (450, 11)], ids=["permanent", "temporary"]
)
def test_refused_recipient_is_retried_only_when_refusal_is_temporary(
    application: Application,
    start_refusing_mail_server: Callable[[int], list[str]],
    code: int,
    attempts: int,
) -> None:
    refused = start_refusing_mail_server(code)

    send_confirmation_mail.delay(application.pk)

    assert len(refused) == attempts


@pytest.mark.django_db
def test_resend_scan_does_not_requeue_permanently_refused_recipient(
    application: Application, start_refusing_mail_server: Callable[[int], list[str]]
) -> None:
    refused = start_refusing_mail_server(550)
    send_confirmation_mail.delay(application.pk)
    Application.objects.filter(pk=application.pk).update(
        created_at=timezone.now() - dt.timedelta(minutes=31)
    )

    with capture_logs() as logs:
        resend_unsent_confirmation_mails.delay()

    assert [log for log in logs if log["event"] == "confirmation_mail_requeued"] == []
    assert len(refused) == 1


@pytest.mark.django_db
def test_resend_scan_is_scheduled_every_10_minutes() -> None:
    scan = PeriodicTask.objects.select_related("interval").get(
        task=resend_unsent_confirmation_mails.name
    )

    assert scan.enabled
    assert scan.interval is not None
    assert (scan.interval.every, scan.interval.period) == (10, "minutes")


@pytest.mark.django_db
@pytest.mark.usefixtures("seoul_8am")
def test_reminder_scan_mails_applications_awaiting_contact_today_in_seoul(
    course: Course, make_application: Callable[..., Application], mailoutbox: list[EmailMessage]
) -> None:
    one_day = dt.timedelta(days=1)
    make_application(course, "today@example.com", contact_date=CONTACT_DAY_IN_SEOUL)
    make_application(
        course,
        "reviewing@example.com",
        contact_date=CONTACT_DAY_IN_SEOUL,
        status=ApplicationStatus.REVIEWING,
    )
    make_application(course, "tomorrow@example.com", contact_date=CONTACT_DAY_IN_SEOUL + one_day)
    make_application(course, "yesterday@example.com", contact_date=CONTACT_DAY_IN_SEOUL - one_day)
    for status in (ApplicationStatus.CANCELED, ApplicationStatus.COMPLETED):
        make_application(
            course,
            f"{status.lower()}@example.com",
            contact_date=CONTACT_DAY_IN_SEOUL,
            status=status,
        )

    send_due_reminder_mails.delay()

    assert sorted(mail.to[0] for mail in mailoutbox) == [
        "reviewing@example.com",
        "today@example.com",
    ]


@pytest.mark.django_db
@pytest.mark.usefixtures("seoul_8am")
def test_reminder_scan_running_twice_sends_one_mail(
    course: Course, make_application: Callable[..., Application], mailoutbox: list[EmailMessage]
) -> None:
    make_application(course, "today@example.com", contact_date=CONTACT_DAY_IN_SEOUL)

    send_due_reminder_mails.delay()
    send_due_reminder_mails.delay()

    assert len(mailoutbox) == 1


@pytest.mark.django_db
def test_reminder_mail_shows_contact_date_and_how_to_change_it(
    application: Application, mailoutbox: list[EmailMessage], settings: Settings
) -> None:
    send_reminder_mail.delay(application.pk)

    [mail] = mailoutbox
    assert mail.subject == "[파이썬 입문] 오늘 담당자가 연락드립니다"
    for body in (mail.body, html_body(mail)):
        assert "2026년 12월 15일(화)" in body
        assert settings.CONTACT_EMAIL in body
        assert settings.CONTACT_PHONE in body


@pytest.mark.django_db
@pytest.mark.parametrize("status", [ApplicationStatus.CANCELED, ApplicationStatus.COMPLETED])
def test_reminder_is_not_sent_once_application_is_closed(
    course: Course,
    make_application: Callable[..., Application],
    mailoutbox: list[EmailMessage],
    status: ApplicationStatus,
) -> None:
    closed = make_application(course, "hong@example.com", status=status)

    send_reminder_mail.delay(closed.pk)

    assert mailoutbox == []


@pytest.mark.django_db
def test_reminder_scan_is_scheduled_hourly_from_8_to_18_in_seoul() -> None:
    scan = PeriodicTask.objects.select_related("crontab").get(task=send_due_reminder_mails.name)

    assert scan.enabled
    assert scan.crontab is not None
    schedule = scan.crontab
    assert (schedule.minute, schedule.hour, schedule.day_of_week) == ("0", "8-18", "*")
    assert (schedule.day_of_month, schedule.month_of_year) == ("*", "*")
    assert str(schedule.timezone) == "Asia/Seoul"
