import pytest
from django.db import OperationalError, connection
from django.test import Client, override_settings
from structlog.testing import capture_logs

UNREACHABLE_REDIS = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": "redis://127.0.0.1:1/0",
    },
}


@pytest.mark.django_db
def test_healthz_reports_ok_when_dependencies_are_reachable(client: Client) -> None:
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {"database": "ok", "cache": "ok"}}


@pytest.mark.django_db
@override_settings(CACHES=UNREACHABLE_REDIS)
def test_healthz_returns_503_names_the_failing_dependency_and_logs_it(client: Client) -> None:
    with capture_logs() as logs:
        response = client.get("/healthz")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "checks": {"database": "ok", "cache": "error"}}
    events = [(log["event"], log["log_level"]) for log in logs]
    assert ("cache_health_check_failed", "error") in events


@pytest.mark.django_db
def test_healthz_returns_503_when_database_is_unreachable(
    client: Client, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unreachable_database() -> None:
        raise OperationalError

    monkeypatch.setattr(connection, "cursor", unreachable_database)

    response = client.get("/healthz")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "checks": {"database": "error", "cache": "ok"}}
