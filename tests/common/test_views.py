import re
from typing import TYPE_CHECKING

import pytest
from django.urls import reverse

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.contrib.auth.models import User
    from django.test import Client

MANAGE_PAGES = [
    ("applications:manage-list", "view_application"),
    ("exports:manage-list", "view_sheetsexport"),
]
MANAGE_PAGE_IDS = ["applications", "exports"]
MANAGE_URL_NAMES = [url_name for url_name, _ in MANAGE_PAGES]


@pytest.mark.django_db
@pytest.mark.parametrize("url_name", MANAGE_URL_NAMES, ids=MANAGE_PAGE_IDS)
def test_anonymous_user_is_sent_to_login(client: Client, url_name: str) -> None:
    url = reverse(url_name)

    response = client.get(url)

    assert response.status_code == 302
    assert response["Location"] == f"/admin/login/?next={url}"


@pytest.mark.django_db
@pytest.mark.parametrize(("url_name", "permission"), MANAGE_PAGES, ids=MANAGE_PAGE_IDS)
@pytest.mark.parametrize("missing", ["permission", "staff"])
def test_user_without_staff_and_view_permission_sees_forbidden_page(
    client: Client,
    make_manager: Callable[..., User],
    url_name: str,
    permission: str,
    missing: str,
) -> None:
    lacks_staff = missing == "staff"
    granted = (permission,) if lacks_staff else ()
    client.force_login(make_manager(*granted, is_staff=not lacks_staff))

    response = client.get(reverse(url_name))

    assert response.status_code == 403
    page = response.content.decode()
    assert "이 페이지를 볼 권한이 없습니다" in page
    assert "관리자 로그인</a>" not in page.split("</header>")[1]


@pytest.mark.django_db
@pytest.mark.parametrize(("url_name", "permission"), MANAGE_PAGES, ids=MANAGE_PAGE_IDS)
def test_staff_with_view_permission_opens_page(
    client: Client, make_manager: Callable[..., User], url_name: str, permission: str
) -> None:
    client.force_login(make_manager(permission))

    response = client.get(reverse(url_name))

    assert response.status_code == 200


@pytest.mark.django_db
def test_menu_shows_only_pages_the_staff_can_open(
    client: Client, make_manager: Callable[..., User]
) -> None:
    client.force_login(make_manager("view_application"))

    page = client.get(reverse("applications:manage-list")).content.decode()

    assert re.search(r'href="/manage/applications/"\s+aria-current="page">신청 목록</a>', page)
    assert "내보내기 기록" not in page
    assert "교육 관리" not in page
    assert "API 문서" in page


@pytest.mark.django_db
def test_menu_links_course_admin_to_staff_who_manage_courses(
    client: Client, make_manager: Callable[..., User]
) -> None:
    client.force_login(make_manager("view_sheetsexport", "change_course"))

    page = client.get(reverse("exports:manage-list")).content.decode()

    assert not re.search(r'class="manage-nav__link"\s+href="/manage/applications/"', page)
    assert re.search(r'href="/manage/exports/"\s+aria-current="page">내보내기 기록</a>', page)
    assert re.search(r'href="/admin/courses/course/"\s+target="_blank"', page)


@pytest.mark.django_db
def test_logging_out_from_manage_page_returns_to_course_list(
    client: Client, make_manager: Callable[..., User]
) -> None:
    client.force_login(make_manager("view_application"))
    page = client.get(reverse("applications:manage-list")).content.decode()
    logout_next = re.findall(r'<input type="hidden"\s+name="next"\s+value="([^"]+)">', page)

    response = client.post(reverse("admin:logout"), {"next": logout_next[0]})

    assert logout_next == ["/", "/"]
    assert response.status_code == 302
    assert response["Location"] == "/"
    assert client.get(reverse("applications:manage-list")).status_code == 302
