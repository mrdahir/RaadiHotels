"""
Guest-Host messaging: Thread per (booking | property) + Message rows.
"""
import uuid
from django.conf import settings
from django.db import models


class Thread(models.Model):
    """Conversation thread between a guest and a host about a property/booking."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    property = models.ForeignKey(
        "properties.Property", on_delete=models.CASCADE, related_name="threads"
    )
    booking = models.ForeignKey(
        "bookings.Booking",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="threads",
    )
    guest = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="guest_threads",
    )
    host = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="host_threads",
    )
    subject = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "messaging_thread"
        ordering = ["-updated_at"]
        indexes = [
            models.Index(fields=["guest", "-updated_at"]),
            models.Index(fields=["host", "-updated_at"]),
        ]

    def __str__(self):
        return f"Thread {self.id} ({self.guest} → {self.host})"


class Message(models.Model):
    """Single message in a thread."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    thread = models.ForeignKey(
        Thread, on_delete=models.CASCADE, related_name="messages"
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_messages"
    )
    body = models.TextField()
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "messaging_message"
        ordering = ["created_at"]

    def __str__(self):
        return f"Message by {self.sender_id} at {self.created_at}"
