from typing import TYPE_CHECKING

import pytest
from django.urls import reverse
from kombu.exceptions import OperationalError

from applications.models import Application
from notifications.tasks import send_confirmation_mail

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.core.mail import EmailMessage
    from django.test import Client
    from pytest_django import DjangoCaptureOnCommitCallbacks

    from courses.models import Course

    type PayloadFactory = Callable[..., dict[str, object]]

CREATE_URL = reverse("applications:api-create")
JSON = "application/json"


@pytest.mark.django_db
def test_confirmation_mail_is_sent_only_after_application_commits(
    client: Client,
    course: Course,
    application_payload: PayloadFactory,
    mailoutbox: list[EmailMessage],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    with django_capture_on_commit_callbacks() as callbacks:
        response = client.post(CREATE_URL, application_payload(course), content_type=JSON)
    unsent_before_commit = list(mailoutbox)

    for callback in callbacks:
        callback()

    assert response.status_code == 201
    assert unsent_before_commit == []
    assert [mail.to for mail in mailoutbox] == [["hong@example.com"]]
    assert course.title in mailoutbox[0].subject
    assert Application.objects.get().confirmation_sent_at is not None


@pytest.mark.django_db
@pytest.mark.usefixtures("unreachable_mail_server")
def test_application_succeeds_while_mail_server_is_down(
    client: Client,
    course: Course,
    application_payload: PayloadFactory,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    with django_capture_on_commit_callbacks(execute=True):
        response = client.post(CREATE_URL, application_payload(course), content_type=JSON)

    assert response.status_code == 201
    assert Application.objects.get().confirmation_sent_at is None


@pytest.mark.django_db
def test_application_succeeds_while_task_queue_is_down(
    client: Client,
    course: Course,
    application_payload: PayloadFactory,
    monkeypatch: pytest.MonkeyPatch,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    def queue_down(*_args: object) -> None:
        message = "Error 111 connecting to redis:6379. Connection refused."
        raise OperationalError(message)

    monkeypatch.setattr(send_confirmation_mail, "delay", queue_down)

    with django_capture_on_commit_callbacks(execute=True):
        response = client.post(CREATE_URL, application_payload(course), content_type=JSON)

    assert response.status_code == 201
    assert Application.objects.filter(email="hong@example.com").exists()


@pytest.mark.django_db
def test_bot_submission_gets_no_confirmation_mail(
    client: Client,
    course: Course,
    application_payload: PayloadFactory,
    mailoutbox: list[EmailMessage],
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    payload = application_payload(course, website="https://spam.example")

    with django_capture_on_commit_callbacks(execute=True):
        client.post(CREATE_URL, payload, content_type=JSON)

    assert mailoutbox == []
