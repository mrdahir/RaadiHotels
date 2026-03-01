"""
Health check for uptime monitoring.
"""
from django.http import JsonResponse
from django.db import connection
from django.core.cache import cache


def health(request):
    """Returns 200 if app and DB are reachable. Used by load balancers / monitoring."""
    status = {"status": "ok", "database": "unknown", "cache": "unknown"}
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        status["database"] = "ok"
    except Exception as e:
        status["database"] = str(e)
        status["status"] = "degraded"
    try:
        cache.set("health_check", 1, 5)
        cache.get("health_check")
        status["cache"] = "ok"
    except Exception as e:
        status["cache"] = str(e)
        if status["status"] == "ok":
            status["status"] = "degraded"
    code = 200 if status["status"] == "ok" else 503
    return JsonResponse(status, status=code)
