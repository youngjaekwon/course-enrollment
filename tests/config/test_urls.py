from io import StringIO
from typing import TYPE_CHECKING, Any

import pytest
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.urls import reverse
from django.views.defaults import permission_denied, server_error
from pytest_django.asserts import assertInHTML

if TYPE_CHECKING:
    from django.test import Client, RequestFactory

ADMIN_APPLICATION_QUERIES = {
    reverse("applications:api-admin-list"): "get",
    reverse("exports:api-csv"): "get",
    reverse("exports:api-sheets"): "post",
}


def documented_parameters(client: Client, path: str, method: str) -> dict[str, Any]:
    schema = client.get(reverse("schema"), {"format": "json"}).json()
    return {each["name"]: each for each in schema["paths"][path][method]["parameters"]}


def test_api_schema_documents_course_endpoints(client: Client) -> None:
    response = client.get(reverse("schema"), {"format": "json"})

    assert response.status_code == 200
    assert {
        "/api/courses/",
        "/api/course-facets/",
        "/api/courses/{slug}/",
        "/api/courses/{slug}/related/",
    } <= set(response.json()["paths"])


def test_swagger_ui_loads_api_schema_with_self_hosted_assets(client: Client) -> None:
    response = client.get(reverse("swagger-ui"))

    page = response.content.decode()
    assert response.status_code == 200
    assert reverse("schema") in page
    assert "/static/drf_spectacular_sidecar/swagger-ui-dist/swagger-ui-bundle.js" in page
    assert "cdn.jsdelivr.net" not in page


def test_every_api_operation_has_summary(client: Client) -> None:
    schema = client.get(reverse("schema"), {"format": "json"}).json()

    missing = [
        f"{method.upper()} {path}"
        for path, operations in schema["paths"].items()
        for method, operation in operations.items()
        if not operation.get("summary")
    ]

    assert missing == []


def test_api_schema_is_valid_and_generates_without_warnings() -> None:
    call_command("spectacular", "--validate", "--fail-on-warn", stdout=StringIO())


def test_admin_application_search_and_ordering_are_documented_alike(client: Client) -> None:
    documented = [
        documented_parameters(client, path, method)
        for path, method in ADMIN_APPLICATION_QUERIES.items()
    ]
    counts = documented_parameters(client, reverse("applications:api-admin-status-counts"), "get")

    first = documented[0]
    assert all(each["search"] == first["search"] for each in [*documented, counts])
    assert all(each["ordering"] == first["ordering"] for each in documented)
    assert first["ordering"]["schema"]["enum"] == [
        "-created_at",
        "created_at",
        "contact_date",
        "-contact_date",
        "name",
        "-name",
    ]


def test_course_search_documents_its_max_length(client: Client) -> None:
    for name in ("courses:api-list", "courses:api-facets"):
        search = documented_parameters(client, reverse(name), "get")["search"]

        assert search["schema"]["maxLength"] == 100


@pytest.mark.django_db
def test_admin_login_is_named_after_service(client: Client) -> None:
    page = client.get(reverse("admin:login")).content.decode()

    assert "<title>로그인 | 아카데미 관리자</title>" in page
    assert '<a href="/admin/">아카데미 관리자</a>' in page
    assert "Django" not in page


def test_unknown_address_shows_not_found_page(client: Client) -> None:
    response = client.get("/no-such-page/")

    assert response.status_code == 404
    page = response.content.decode()
    assertInHTML(
        '<h1 class="error-page__title">'
        '요청하신 페이지를<br class="error-page__narrow"> 찾을 수 없습니다</h1>',
        page,
    )
    assertInHTML('<a class="button button--primary" href="/">교육 목록으로</a>', page)


def test_forbidden_page_offers_login_to_anonymous_user(rf: RequestFactory) -> None:
    request = rf.get("/manage/applications/", {"status": "RECEIVED"})
    request.user = AnonymousUser()

    response = permission_denied(request, PermissionDenied())

    assert response.status_code == 403
    page = response.content.decode()
    assert "관리자만 볼 수 있는 페이지입니다" in page
    assert (
        'href="/admin/login/?next=/manage/applications/%3Fstatus%3DRECEIVED">관리자 로그인</a>'
        in page
    )


def test_server_error_page_does_not_depend_on_other_templates_or_static_files(
    rf: RequestFactory,
) -> None:
    response = server_error(rf.get("/"))

    assert response.status_code == 500
    page = response.content.decode()
    assert "일시적인 오류가 발생했습니다" in page
    assert "/static/" not in page
