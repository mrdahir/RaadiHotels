from celery import shared_task
from django.utils import timezone
from datetime import timedelta


@shared_task
def send_booking_confirmation_email(booking_id):
    """Send email after booking is confirmed (e.g. after payment)."""
    from bookings.models import Booking
    from django.core.mail import send_mail
    from django.conf import settings

    try:
        booking = Booking.objects.get(pk=booking_id)
    except Booking.DoesNotExist:
        return
    if booking.status != "confirmed":
        return
    send_mail(
        subject=f"Booking confirmed – {booking.property.title}",
        message=f"Your booking from {booking.check_in} to {booking.check_out} is confirmed.",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[booking.guest.email],
        fail_silently=True,
    )


@shared_task
def send_checkin_reminders():
    """Run periodically; send reminder for check-ins in next 24h."""
    from bookings.models import Booking
    from django.core.mail import send_mail
    from django.conf import settings

    tomorrow = (timezone.now() + timedelta(hours=24)).date()
    bookings = Booking.objects.filter(
        check_in=tomorrow,
        status=Booking.Status.CONFIRMED,
    ).select_related("property", "guest")
    for booking in bookings:
        send_mail(
            subject=f"Reminder: Check-in tomorrow – {booking.property.title}",
            message=f"Your check-in is tomorrow ({booking.check_in}).",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[booking.guest.email],
            fail_silently=True,
        )
