from io import StringIO
from typing import TYPE_CHECKING, Any

from django.core.management import call_command
from django.urls import reverse

if TYPE_CHECKING:
    from django.test import Client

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
