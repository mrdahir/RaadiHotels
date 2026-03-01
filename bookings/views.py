from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from .models import Booking
from .services import BookingService


@login_required
def booking_create(request):
    if request.method == "POST":
        prop_id = request.POST.get("property_id")
        check_in = request.POST.get("check_in")
        check_out = request.POST.get("check_out")
        idempotency_key = (
            request.POST.get("idempotency_key")
            or request.headers.get("X-Idempotency-Key")
        )
        try:
            from datetime import datetime

            booking, created = BookingService.create_booking(
                property_id=prop_id,
                guest_id=request.user.id,
                check_in=datetime.fromisoformat(check_in).date(),
                check_out=datetime.fromisoformat(check_out).date(),
                guests_count=int(request.POST.get("guests_count", 1)),
                idempotency_key=idempotency_key,
            )
            if created:
                BookingService.confirm_on_arrival(booking.pk)
                messages.success(
                    request,
                    "Booking confirmed! You'll pay at the property on arrival.",
                )
            else:
                messages.info(request, "Booking already exists (idempotent).")
            return redirect("booking_detail", pk=booking.pk)
        except Exception as e:
            messages.error(request, str(e))
    return render(request, "bookings/booking_form.html")


@login_required
def booking_detail(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_related("property", "guest"),
        pk=pk,
    )
    is_owner = booking.guest_id == request.user.id
    is_host = booking.property.host_id == request.user.id
    if not (is_owner or is_host or request.user.is_staff):
        return redirect("home")
    can_review = (
        is_owner
        and booking.status == Booking.Status.COMPLETED
        and not hasattr(booking, "review")
    )
    return render(
        request,
        "bookings/booking_detail.html",
        {"booking": booking, "can_review": can_review},
    )


@login_required
@require_POST
def booking_cancel(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if booking.guest_id != request.user.id:
        return redirect("home")
    try:
        _, refund = BookingService.cancel_booking(booking.pk)
        messages.success(
            request, f"Booking cancelled. Refund: {refund} {booking.currency}"
        )
    except ValueError as e:
        messages.error(request, str(e))
    return redirect("booking_detail", pk=pk)


@login_required
@require_POST
def booking_confirm(request, pk):
    """Host confirms a pending booking."""
    booking = get_object_or_404(Booking, pk=pk)
    if booking.property.host_id != request.user.id and not request.user.is_staff:
        return redirect("home")
    try:
        BookingService.confirm_on_arrival(booking.pk)
        messages.success(request, "Booking confirmed for pay-at-property.")
    except ValueError as e:
        messages.error(request, str(e))
    return redirect("booking_detail", pk=pk)
