"""
Booking with state machine, soft-delete, commission stored at booking time.
Immutable financial fields once CONFIRMED.
"""
import uuid
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone


class Booking(models.Model):
    """
    PENDING → CONFIRMED → CHECKED_IN → COMPLETED
                        ↘ CANCELLED (soft-delete, deleted_at set)
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        CONFIRMED_ON_ARRIVAL = "confirmed_on_arrival", "Confirmed – Pay at Property"
        CHECKED_IN = "checked_in", "Checked In"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # Idempotency: prevent duplicate bookings from client retries
    idempotency_key = models.CharField(max_length=64, unique=True, null=True, blank=True)
    property = models.ForeignKey(
        "properties.Property", on_delete=models.PROTECT, related_name="bookings"
    )
    guest = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bookings"
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    check_in = models.DateField()
    check_out = models.DateField()
    guests_count = models.PositiveIntegerField(default=1)
    # Immutable after confirmation (stored at booking time)
    total_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0")
    )
    commission_rate = models.DecimalField(
        max_digits=5, decimal_places=4, default=Decimal("0.15")
    )
    commission_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0")
    )
    currency = models.CharField(max_length=3, default="USD")
    # Soft-delete for audit trail
    deleted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "bookings_booking"
        indexes = [
            models.Index(fields=["property", "check_in", "check_out"]),
            models.Index(fields=["guest", "status"]),
        ]

    def __str__(self):
        return f"{self.property_id} {self.check_in}–{self.check_out} ({self.status})"


class CancellationPolicy(models.Model):
    """Rule: e.g. full refund >14d, 50% 7–14d, 0% <7d."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    days_before_checkin = models.PositiveIntegerField()  # e.g. 14
    refund_percent = models.DecimalField(max_digits=5, decimal_places=2)  # 100, 50, 0

    class Meta:
        db_table = "bookings_cancellation_policy"
