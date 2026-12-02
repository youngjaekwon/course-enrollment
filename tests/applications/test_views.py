import datetime as dt
import re
from typing import TYPE_CHECKING

import pytest
from django.urls import reverse
from django.utils import timezone
from pytest_django.asserts import assertInHTML

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.test import Client
    from pytest_django.fixtures import Settings

    from courses.models import Course

pytestmark = pytest.mark.django_db

LIST_PAGE_URL = reverse("applications:manage-list")
LIST_URL = reverse("courses:list")


def apply_url(course: Course) -> str:
    return reverse("applications:apply", kwargs={"slug": course.slug})


def done_url(course: Course) -> str:
    return reverse("applications:apply-done", kwargs={"slug": course.slug})


def detail_url(course: Course) -> str:
    return reverse("courses:detail", kwargs={"slug": course.slug})


def test_apply_page_shows_course_summary_and_form_fields_named_like_api(
    client: Client, course: Course
) -> None:
    page = client.get(apply_url(course)).content.decode()

    assertInHTML('<strong class="apply-course__title">파이썬 입문</strong>', page)
    assert f'data-course="{course.slug}"' in page
    for name in ("name", "phone", "email", "postal_code", "address", "address_detail"):
        assert f'name="{name}"' in page
    today = timezone.localdate().isoformat()
    assert re.search(
        r'name="contact_date"\s+aria-describedby="contact_date-help contact_date-error"\s+'
        rf'required\s+min="{today}"\s+max="{course.start_date.isoformat()}"',
        page,
    )
    assert re.search(
        r'id="privacy_agreed"\s+name="privacy_agreed"\s+type="checkbox"\s+required', page
    )
    assertInHTML('<input id="website" name="website" tabindex="-1" autocomplete="off">', page)


def test_apply_page_inputs_stop_at_stored_length(client: Client, course: Course) -> None:
    page = client.get(apply_url(course)).content.decode()

    for name, max_length in (("name", 50), ("email", 254), ("address_detail", 200)):
        assert re.search(rf'<input[^>]*\sname="{name}"[^>]*\smaxlength="{max_length}"', page)


def test_apply_page_explains_personal_data_use_before_consent(
    client: Client, course: Course
) -> None:
    page = client.get(apply_url(course)).content.decode()

    assertInHTML("<dt>보관 기간</dt><dd>삭제를 요청하실 때까지</dd>", page)
    assert "거부하면 교육을 신청할 수 없습니다." in page


def test_apply_page_completion_panel_shows_contact(
    client: Client, course: Course, settings: Settings
) -> None:
    settings.CONTACT_EMAIL = "help@academy.test"
    settings.CONTACT_PHONE = "02-1234-5678"

    page = client.get(apply_url(course)).content.decode()

    assertInHTML('<a href="mailto:help@academy.test">help@academy.test</a>', page)
    assertInHTML('<a href="tel:02-1234-5678">02-1234-5678</a>', page)


def test_closed_course_apply_page_shows_notice_instead_of_form(
    client: Client, make_course: Callable[..., Course]
) -> None:
    yesterday = timezone.localdate() - dt.timedelta(days=1)
    course = make_course("마감된 교육", recruitment_deadline=yesterday)

    page = client.get(apply_url(course)).content.decode()

    assert "data-apply-form" not in page
    assert "모집이 마감된 교육입니다." in page


@pytest.mark.parametrize("days_until_deadline", [30, -1], ids=["recruiting", "closed"])
def test_done_page_shows_receipt_notice_without_form(
    client: Client, make_course: Callable[..., Course], days_until_deadline: int
) -> None:
    deadline = timezone.localdate() + dt.timedelta(days=days_until_deadline)
    course = make_course("파이썬 입문", recruitment_deadline=deadline)

    page = client.get(done_url(course)).content.decode()

    assertInHTML('<p class="apply-done__lead">확인 메일을 확인해 주세요.</p>', page)
    assertInHTML(f'<a class="button" href="{detail_url(course)}">교육 소개로</a>', page)
    assertInHTML(f'<a class="button button--primary" href="{LIST_URL}">다른 교육 보기</a>', page)
    assert "data-apply-form" not in page
    assert "모집이 마감된 교육입니다." not in page


@pytest.mark.parametrize(
    ("page_url", "heading"),
    [(apply_url, "신청서 작성"), (done_url, "신청 완료")],
    ids=["form", "done"],
)
def test_apply_and_done_pages_have_their_own_title_and_heading(
    client: Client, course: Course, page_url: Callable[[Course], str], heading: str
) -> None:
    page = client.get(page_url(course)).content.decode()

    assert f"<title>{heading}: 파이썬 입문 | 아카데미</title>" in page
    assert len(re.findall(rf"<h1 [^>]*>{heading}</h1>", page)) == 2


def test_apply_form_names_done_page_address(client: Client, course: Course) -> None:
    page = client.get(apply_url(course)).content.decode()

    assert f'data-done-url="{done_url(course)}"' in page


def test_apply_page_of_inactive_course_is_not_found(
    client: Client, make_course: Callable[..., Course]
) -> None:
    course = make_course("비공개 교육", is_active=False)

    response = client.get(apply_url(course))

    assert response.status_code == 404


def test_list_page_fills_conditions_from_query(
    staff_client: Client, make_course: Callable[..., Course]
) -> None:
    open_course = make_course("파이썬 입문")
    make_course("지난 교육", is_active=False)

    page = staff_client.get(
        LIST_PAGE_URL,
        {"search": "홍길동", "status": "REVIEWING", "course": open_course.slug, "page_size": "50"},
    ).content.decode()

    assert re.search(r'name="search"\s+value="홍길동"', page)
    assertInHTML('<option value="REVIEWING" selected>확인중</option>', page)
    assertInHTML(f'<option value="{open_course.slug}" selected>파이썬 입문</option>', page)
    assert ">지난 교육 (비공개)</option>" in page
    assertInHTML('<option value="50" selected>50개씩</option>', page)


def test_list_page_names_bulk_status_targets(staff_client: Client) -> None:
    page = staff_client.get(LIST_PAGE_URL).content.decode()

    assertInHTML('<option value="RECEIVED">접수로</option>', page)
    assertInHTML('<option value="REVIEWING">확인중으로</option>', page)
    assertInHTML('<option value="CANCELED">취소로</option>', page)


def test_list_page_waits_for_api_with_busy_table(staff_client: Client) -> None:
    page = staff_client.get(LIST_PAGE_URL).content.decode()

    assert re.search(r'aria-label="신청 목록"\s+aria-busy="true"', page)
    assert '<template id="application-row">' in page
    assert re.search(r'<option value="">최근 접수순</option>\s*<option value="created_at">', page)
