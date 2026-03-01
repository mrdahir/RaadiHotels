from celery import Celery
from decouple import config

import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("raadihotels")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

app.conf.broker_url = config("CELERY_BROKER_URL", default="redis://127.0.0.1:6379/3")
app.conf.result_backend = config("CELERY_RESULT_BACKEND", default="redis://127.0.0.1:6379/4")
app.conf.timezone = "UTC"
app.conf.beat_schedule = {
    "reminder-24h": {
        "task": "notifications.tasks.send_checkin_reminders",
        "schedule": 3600.0,  # every hour; filter to 24h before check-in in task
    },
}
