import re
from typing import TYPE_CHECKING

import pytest
from django.urls import reverse
from pytest_django.asserts import assertInHTML

if TYPE_CHECKING:
    from django.test import Client
    from pytest_django.fixtures import Settings

CATALOG_URL_NAMES = ["component-catalog", "component-catalog-manage"]
MANAGE_CATALOG_URL = "/_components/manage/"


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

    assert 'aria-describedby="c-error-error" aria-invalid="true"' in page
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

    assert 'target="_blank" rel="noopener"><span data-slot="action">시트 열기</span>' in page
    assert re.search(
        r'class="icon toast__new-tab"\s+width="13"\s+height="13"'
        r' role="img" aria-label="새 창에서 열림"',
        page,
    )


@pytest.mark.django_db
def test_manage_layout_shows_menu_to_staff(staff_client: Client, settings: Settings) -> None:
    settings.DEBUG = True

    page = staff_client.get(MANAGE_CATALOG_URL).content.decode()

    assert 'aria-label="관리 메뉴"' in page
    assert "staff</strong>님" in page
    assert 'name="login-url" content="/admin/login/"' in page


def test_manage_layout_hides_menu_from_anonymous_user(client: Client, settings: Settings) -> None:
    settings.DEBUG = True

    page = client.get(MANAGE_CATALOG_URL).content.decode()

    assert 'aria-label="관리 메뉴"' not in page
    assert 'href="/admin/login/?next=/_components/manage/"' in page
