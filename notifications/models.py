"""
In-app and email notifications.
"""
import uuid
from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Kind(models.TextChoices):
        BOOKING_CONFIRMED = "booking_confirmed", "Booking confirmed"
        REMINDER_24H = "reminder_24h", "Check-in reminder (24h)"
        CANCELLED = "cancelled", "Booking cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    kind = models.CharField(max_length=50, choices=Kind.choices)
    title = models.CharField(max_length=255)
    body = models.TextField(blank=True)
    link = models.URLField(blank=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications_notification"
