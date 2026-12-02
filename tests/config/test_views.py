import re
from typing import TYPE_CHECKING

import pytest
from django.urls import reverse
from pytest_django.asserts import assertInHTML

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.contrib.auth.models import User
    from django.test import Client
    from pytest_django.fixtures import Settings

CATALOG_URL_NAMES = ["component-catalog", "component-catalog-manage"]
MANAGE_CATALOG_URL = "/_components/manage/"
MANAGE_URL = "/manage/"
ADMIN_MANAGE_LINK = '<a href="/manage/">신청 관리</a>'


@pytest.mark.parametrize("url_name", CATALOG_URL_NAMES)
def test_component_catalog_is_not_found_without_debug(client: Client, url_name: str) -> None:
    response = client.get(reverse(url_name))

    assert response.status_code == 404


@pytest.mark.parametrize("url_name", CATALOG_URL_NAMES)
def test_component_catalog_opens_in_debug(
    client: Client, settings: Settings, url_name: str
) -> None:
    settings.DEBUG = True

    response = client.get(reverse(url_name))

    assert response.status_code == 200


def test_public_catalog_renders_field_error_state(client: Client, settings: Settings) -> None:
    settings.DEBUG = True

    page = client.get(reverse("component-catalog")).content.decode()

    assert re.search(r'aria-describedby="c-error-error"\s+aria-invalid="true"', page)
    assert "지난 날짜는 선택할 수 없습니다." in page


def test_pagination_marks_current_page_and_keeps_other_query(
    client: Client, settings: Settings
) -> None:
    settings.DEBUG = True

    page = client.get(reverse("component-catalog"), {"category": "data", "page": "1"})

    html = page.content.decode()
    assertInHTML(
        '<span class="pagination__page" aria-current="page" data-slot="number">1</span>', html
    )
    assert re.search(r'pagination__step--previous"\s+aria-disabled="true"', html)
    assertInHTML(
        '<a class="pagination__page" href="?category=data&amp;page=2" data-slot="number">2</a>',
        html,
    )


def test_toast_link_opening_new_tab_is_labeled(client: Client, settings: Settings) -> None:
    settings.DEBUG = True

    page = client.get(reverse("component-catalog")).content.decode()

    assert re.search(
        r'target="_blank"\s+rel="noopener"><span data-slot="action">시트 열기</span>', page
    )
    assert re.search(
        r'class="icon toast__new-tab"\s+width="13"\s+height="13"'
        r'\s+role="img"\s+aria-label="새 창에서 열림"',
        page,
    )


@pytest.mark.django_db
def test_manage_layout_shows_menu_to_staff(staff_client: Client, settings: Settings) -> None:
    settings.DEBUG = True

    page = staff_client.get(MANAGE_CATALOG_URL).content.decode()

    assert 'aria-label="관리 메뉴"' in page
    assert "staff</strong>님" in page
    assert re.search(r'name="login-url"\s+content="/admin/login/"', page)


def test_manage_layout_hides_menu_from_anonymous_user(client: Client, settings: Settings) -> None:
    settings.DEBUG = True

    page = client.get(MANAGE_CATALOG_URL).content.decode()

    assert 'aria-label="관리 메뉴"' not in page
    assert 'href="/admin/login/?next=/_components/manage/"' in page


@pytest.mark.django_db
def test_manage_entry_sends_anonymous_user_to_login(client: Client) -> None:
    response = client.get(MANAGE_URL)

    assert response.status_code == 302
    assert response["Location"] == "/admin/login/?next=/manage/"


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("codenames", "first_page"),
    [
        (("view_application", "view_sheetsexport"), "/manage/applications/"),
        (("view_sheetsexport",), "/manage/exports/"),
    ],
    ids=["applications", "exports"],
)
def test_manage_entry_sends_staff_to_first_page_they_can_open(
    client: Client,
    make_manager: Callable[..., User],
    codenames: tuple[str, ...],
    first_page: str,
) -> None:
    client.force_login(make_manager(*codenames))

    response = client.get(MANAGE_URL)

    assert response.status_code == 302
    assert response["Location"] == first_page


@pytest.mark.django_db
@pytest.mark.parametrize("missing", ["permission", "staff"])
def test_manage_entry_forbids_user_who_cannot_open_any_page(
    client: Client, make_manager: Callable[..., User], missing: str
) -> None:
    lacks_staff = missing == "staff"
    granted = "view_application" if lacks_staff else "change_course"
    client.force_login(make_manager(granted, is_staff=not lacks_staff))

    response = client.get(MANAGE_URL)

    assert response.status_code == 403
    assert "이 페이지를 볼 권한이 없습니다" in response.content.decode()


@pytest.mark.django_db
def test_admin_links_manage_pages_to_staff_who_can_open_them(staff_client: Client) -> None:
    page = staff_client.get(reverse("admin:index")).content.decode()

    assert ADMIN_MANAGE_LINK in page
    assert '<a href="/">사이트 보기</a>' in page


@pytest.mark.django_db
def test_admin_hides_manage_link_from_staff_who_cannot_open_manage_pages(
    client: Client, make_manager: Callable[..., User]
) -> None:
    client.force_login(make_manager("change_course"))

    page = client.get(reverse("admin:index")).content.decode()

    assert '<a href="/">사이트 보기</a>' in page
    assert ADMIN_MANAGE_LINK not in page
