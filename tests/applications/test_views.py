from typing import TYPE_CHECKING

import pytest
from django.urls import reverse

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.test import Client

    from courses.models import Course

LIST_PAGE_URL = reverse("applications:manage-list")


@pytest.mark.django_db
def test_list_page_fills_conditions_from_query(
    staff_client: Client, make_course: Callable[..., Course]
) -> None:
    open_course = make_course("파이썬 입문")
    make_course("지난 교육", is_active=False)

    page = staff_client.get(
        LIST_PAGE_URL,
        {"search": "홍길동", "status": "REVIEWING", "course": open_course.slug, "page_size": "50"},
    ).content.decode()

    assert 'name="search" value="홍길동"' in page
    assert '<option value="REVIEWING" selected>확인중</option>' in page
    assert f'<option value="{open_course.slug}" selected>파이썬 입문</option>' in page
    assert ">지난 교육 (비공개)</option>" in page
    assert '<option value="50" selected>50개씩</option>' in page


@pytest.mark.django_db
def test_list_page_names_bulk_status_targets(staff_client: Client) -> None:
    page = staff_client.get(LIST_PAGE_URL).content.decode()

    assert '<option value="RECEIVED">접수로</option>' in page
    assert '<option value="REVIEWING">확인중으로</option>' in page
    assert '<option value="CANCELED">취소로</option>' in page


@pytest.mark.django_db
def test_list_page_waits_for_api_with_busy_table(staff_client: Client) -> None:
    page = staff_client.get(LIST_PAGE_URL).content.decode()

    assert 'aria-label="신청 목록" aria-busy="true"' in page
    assert '<template id="application-row">' in page
    assert '<option value="">최근 접수순</option><option value="created_at">' in page
