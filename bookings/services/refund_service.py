"""
Refund calculation based on cancellation policy (days before check-in).
"""
from decimal import Decimal
from django.utils import timezone


class RefundService:
    """Partial refund logic from timeline rules."""

    # Default policy: (days_before_checkin, refund_percent)
    DEFAULT_RULES = [
        (14, Decimal("100")),
        (7, Decimal("50")),
        (0, Decimal("0")),
    ]

    @classmethod
    def calculate_refund(cls, booking):
        """Return refund amount based on cancellation policy and check_in date."""
        if booking.status != "cancelled":
            return Decimal("0")
        now = timezone.now().date()
        check_in = booking.check_in
        days_before = (check_in - now).days if check_in > now else 0
        for threshold, percent in cls.DEFAULT_RULES:
            if days_before >= threshold:
                return (booking.total_amount * percent / Decimal("100")).quantize(
                    Decimal("0.01")
                )
        return Decimal("0")
