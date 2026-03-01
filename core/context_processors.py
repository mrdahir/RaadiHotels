from django.conf import settings


def settings_context(request):
    """Expose safe settings to templates (e.g. DEBUG for dev-only UI)."""
    return {
        "DEBUG": getattr(settings, "DEBUG", False),
        "COMMISSION_RATE": getattr(settings, "BOOKING_COMMISSION_RATE", 0.15),
    }
