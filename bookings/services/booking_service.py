"""
Booking service: atomic creation with select_for_update(skip_locked=True),
idempotency, commission calculation, state transitions, cancellation/refund.
"""
from decimal import Decimal
from django.db import transaction
from django.utils import timezone

from properties.models import Property, PropertyAvailability
from .refund_service import RefundService


class BookingService:
    """Handles atomic booking creation and state transitions."""

    @staticmethod
    @transaction.atomic
    def create_booking(
        *,
        property_id,
        guest_id,
        check_in,
        check_out,
        guests_count=1,
        idempotency_key=None,
        commission_rate=None,
    ):
        """
        Create a booking atomically: lock availability rows with skip_locked
        to prevent double-booking under concurrency. Idempotency key returns
        existing booking if provided.
        """
        from bookings.models import Booking

        if idempotency_key:
            existing = Booking.objects.filter(idempotency_key=idempotency_key).first()
            if existing:
                return existing, False  # idempotent: return existing

        prop = Property.objects.select_for_update().get(pk=property_id)
        rate = commission_rate or Decimal("0.15")

        # Lock availability rows in range (skip_locked to avoid blocking)
        overlapping = (
            PropertyAvailability.objects.filter(
                property_id=property_id,
                start_date__lt=check_out,
                end_date__gt=check_in,
                is_available=True,
            )
            .select_for_update(skip_locked=True)
            .order_by("start_date")
        )
        rows = list(overlapping)
        if not rows:
            raise ValueError("No available slots for the selected dates")

        # Verify full coverage
        covered = set()
        for r in rows:
            for d in [r.start_date, r.end_date]:
                if check_in <= d < check_out or (d == check_out and r.end_date >= check_out):
                    covered.add(d)
        from datetime import timedelta
        current = check_in
        while current < check_out:
            if current not in covered and not any(
                r.start_date <= current < r.end_date for r in rows
            ):
                raise ValueError("Dates not fully available")
            current += timedelta(days=1)

        # Compute total from property/availability prices
        total = Decimal("0")
        current = check_in
        while current < check_out:
            price = prop.base_price_per_night
            for r in rows:
                if r.start_date <= current < r.end_date and r.price_per_night:
                    price = r.price_per_night
                    break
            total += price
            current += timedelta(days=1)
        commission_amount = (total * rate).quantize(Decimal("0.01"))

        booking = Booking.objects.create(
            property=prop,
            guest_id=guest_id,
            check_in=check_in,
            check_out=check_out,
            guests_count=guests_count,
            idempotency_key=idempotency_key or None,
            status=Booking.Status.PENDING,
            total_amount=total,
            commission_rate=rate,
            commission_amount=commission_amount,
            currency=prop.currency,
        )
        return booking, True

    @staticmethod
    @transaction.atomic
    def confirm_booking(booking_id):
        """Move to CONFIRMED (e.g. after payment)."""
        from bookings.models import Booking

        booking = Booking.objects.select_for_update().get(pk=booking_id)
        if booking.status != Booking.Status.PENDING:
            raise ValueError(f"Invalid state for confirm: {booking.status}")
        booking.status = Booking.Status.CONFIRMED
        booking.save(update_fields=["status", "updated_at"])
        return booking

    @staticmethod
    @transaction.atomic
    def confirm_on_arrival(booking_id):
        """
        Deferred-payment flow: PENDING → CONFIRMED_ON_ARRIVAL.
        Guest pays at the property. No Payment record required.
        Availability rows are already locked at create_booking() time.
        """
        from bookings.models import Booking

        booking = Booking.objects.select_for_update().get(pk=booking_id)
        if booking.status != Booking.Status.PENDING:
            raise ValueError(f"Invalid state for confirm-on-arrival: {booking.status}")
        booking.status = Booking.Status.CONFIRMED_ON_ARRIVAL
        booking.save(update_fields=["status", "updated_at"])
        return booking

    @staticmethod
    @transaction.atomic
    def check_in(booking_id):
        """Move to CHECKED_IN from either confirmed state."""
        from bookings.models import Booking

        booking = Booking.objects.select_for_update().get(pk=booking_id)
        valid = (Booking.Status.CONFIRMED, Booking.Status.CONFIRMED_ON_ARRIVAL)
        if booking.status not in valid:
            raise ValueError(f"Invalid state for check-in: {booking.status}")
        booking.status = Booking.Status.CHECKED_IN
        booking.save(update_fields=["status", "updated_at"])
        return booking

    @staticmethod
    @transaction.atomic
    def complete(booking_id):
        """Mark booking as COMPLETED after check-out."""
        from bookings.models import Booking

        booking = Booking.objects.select_for_update().get(pk=booking_id)
        if booking.status != Booking.Status.CHECKED_IN:
            raise ValueError(f"Invalid state for completion: {booking.status}")
        booking.status = Booking.Status.COMPLETED
        booking.save(update_fields=["status", "updated_at"])
        return booking

    @staticmethod
    @transaction.atomic
    def cancel_booking(booking_id, reason=None):
        """Soft-delete: set status CANCELLED and deleted_at. Apply refund policy."""
        from bookings.models import Booking

        booking = Booking.objects.select_for_update().get(pk=booking_id)
        cancellable = (
            Booking.Status.PENDING,
            Booking.Status.CONFIRMED,
            Booking.Status.CONFIRMED_ON_ARRIVAL,
        )
        if booking.status not in cancellable:
            raise ValueError(f"Cannot cancel in state {booking.status}")
        booking.status = Booking.Status.CANCELLED
        booking.deleted_at = timezone.now()
        booking.save(update_fields=["status", "deleted_at", "updated_at"])
        refund = RefundService.calculate_refund(booking)
        return booking, refund
