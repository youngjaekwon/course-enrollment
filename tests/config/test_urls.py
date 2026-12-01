from io import StringIO
from typing import TYPE_CHECKING

from django.core.management import call_command
from django.urls import reverse

if TYPE_CHECKING:
    from django.test import Client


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
