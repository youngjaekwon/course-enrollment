import structlog
from django.core.cache import cache
from django.db import connection
from django.http import HttpRequest, JsonResponse
from django.views.decorators.http import require_GET

logger = structlog.get_logger(__name__)

PROBE_KEY = "healthz:probe"


def database_is_reachable() -> bool:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        logger.exception("database_health_check_failed")
        return False
    return True


def cache_is_reachable() -> bool:
    try:
        cache.set(PROBE_KEY, "ok", timeout=5)
        value: object = cache.get(PROBE_KEY)
    except Exception:
        logger.exception("cache_health_check_failed")
        return False
    return value == "ok"


@require_GET
def healthz(_request: HttpRequest) -> JsonResponse:
    checks = {"database": database_is_reachable(), "cache": cache_is_reachable()}
    healthy = all(checks.values())
    return JsonResponse(
        {
            "status": "ok" if healthy else "error",
            "checks": {name: "ok" if ok else "error" for name, ok in checks.items()},
        },
        status=200 if healthy else 503,
    )
