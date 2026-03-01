from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum, Q, Avg
from django.utils import timezone

from bookings.models import Booking
from properties.models import Property
from reviews.models import Review


@login_required
def dashboard_redirect(request):
    """Route to role-specific dashboard with dynamic data."""
    user = request.user
    if user.role == user.Role.ADMIN:
        return _admin_dashboard(request)
    if user.is_host:
        return _host_dashboard(request)
    return _traveler_dashboard(request)


def _traveler_dashboard(request):
    user = request.user
    now = timezone.now().date()
    bookings_qs = Booking.objects.filter(guest=user).exclude(
        status=Booking.Status.CANCELLED
    )
    upcoming = bookings_qs.filter(check_in__gte=now).count()
    past = bookings_qs.filter(check_out__lt=now).count()
    review_count = Review.objects.filter(author=user).count()

    recent_bookings = (
        bookings_qs.select_related("property")
        .order_by("-created_at")[:5]
    )
    return render(
        request,
        "accounts/dashboard_traveler.html",
        {
            "upcoming_count": upcoming,
            "past_count": past,
            "review_count": review_count,
            "recent_bookings": recent_bookings,
        },
    )


def _host_dashboard(request):
    user = request.user
    props = Property.objects.filter(host=user)
    active_count = props.filter(is_active=True).count()

    host_bookings = Booking.objects.filter(property__host=user).exclude(
        status=Booking.Status.CANCELLED
    )
    pending = host_bookings.filter(status=Booking.Status.PENDING).count()

    year_start = timezone.now().replace(month=1, day=1).date()
    completed = host_bookings.filter(
        status__in=[
            Booking.Status.COMPLETED,
            Booking.Status.CONFIRMED,
            Booking.Status.CONFIRMED_ON_ARRIVAL,
        ],
        check_out__gte=year_start,
    )
    revenue_ytd = completed.aggregate(total=Sum("total_amount"))["total"] or 0

    avg_rating = Review.objects.filter(property__host=user).aggregate(
        avg=Avg("rating")
    )["avg"]

    recent_bookings = (
        host_bookings.select_related("property", "guest")
        .order_by("-created_at")[:5]
    )
    return render(
        request,
        "accounts/dashboard_host.html",
        {
            "active_listings": active_count,
            "pending_bookings": pending,
            "revenue_ytd": revenue_ytd,
            "avg_rating": round(avg_rating, 1) if avg_rating else None,
            "recent_bookings": recent_bookings,
        },
    )


def _admin_dashboard(request):
    from accounts.models import User

    total_users = User.objects.count()
    total_properties = Property.objects.count()
    total_bookings = Booking.objects.exclude(
        status=Booking.Status.CANCELLED
    ).count()
    total_revenue = Booking.objects.filter(
        status__in=[
            Booking.Status.COMPLETED,
            Booking.Status.CONFIRMED,
            Booking.Status.CONFIRMED_ON_ARRIVAL,
        ]
    ).aggregate(total=Sum("total_amount"))["total"] or 0

    return render(
        request,
        "accounts/dashboard_admin.html",
        {
            "total_users": total_users,
            "total_properties": total_properties,
            "total_bookings": total_bookings,
            "total_revenue": total_revenue,
        },
    )
