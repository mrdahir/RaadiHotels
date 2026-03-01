"""
Development settings.
"""
from .base import *

DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# Switch to PostgreSQL later by using:
# "ENGINE": "django.db.backends.postgresql",
# "NAME": config("DB_NAME", default="Raadi"),
# "USER": config("DB_USER", default="postgres"),
# "PASSWORD": config("DB_PASSWORD", default="Mama62"),
# "HOST": config("DB_HOST", default="127.0.0.1"),
# "PORT": config("DB_PORT", default="5432"),
# "CONN_MAX_AGE": 0,

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    },
    "availability": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "TIMEOUT": 300},
    "search": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "TIMEOUT": 600},
}

CELERY_TASK_ALWAYS_EAGER = True  # Run Celery tasks synchronously in dev
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Sentry placeholder - set DSN to enable
SENTRY_DSN = config("SENTRY_DSN", default=None)
