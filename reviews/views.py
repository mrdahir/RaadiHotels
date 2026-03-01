from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST

from properties.models import Property
from bookings.models import Booking
from .models import Review
from .forms import ReviewForm


def property_reviews(request, slug):
    """Paginated reviews for a property. Supports HTMX infinite scroll."""
    prop = get_object_or_404(Property, slug=slug, is_active=True)
    qs = Review.objects.filter(property=prop).select_related("author").order_by("-created_at")
    paginator = Paginator(qs, 10)
    page_obj = paginator.get_page(request.GET.get("page", 1))

    context = {
        "property": prop,
        "reviews": page_obj.object_list,
        "page_obj": page_obj,
        "avg_rating": _avg_rating(prop),
        "review_count": qs.count(),
    }
    if getattr(request, "htmx", False):
        return render(request, "reviews/partials/review_list.html", context)
    return render(request, "reviews/property_reviews.html", context)


@login_required
@require_POST
def review_create(request):
    """
    Create a review for a completed booking.
    Enforces: one review per (property, author) and booking must be COMPLETED.
    """
    booking_id = request.POST.get("booking_id")
    booking = get_object_or_404(
        Booking.objects.select_related("property"),
        pk=booking_id,
        guest=request.user,
    )
    if booking.status != Booking.Status.COMPLETED:
        messages.error(request, "You can only review completed stays.")
        return redirect("booking_detail", pk=booking.pk)

    if Review.objects.filter(property=booking.property, author=request.user).exists():
        messages.info(request, "You have already reviewed this property.")
        return redirect("property_reviews", slug=booking.property.slug)

    form = ReviewForm(request.POST)
    if form.is_valid():
        review = form.save(commit=False)
        review.property = booking.property
        review.booking = booking
        review.author = request.user
        review.save()
        messages.success(request, "Thank you for your review!")
        return redirect("property_reviews", slug=booking.property.slug)

    messages.error(request, "Please correct the errors below.")
    return redirect("booking_detail", pk=booking.pk)


def _avg_rating(prop):
    from django.db.models import Avg
    result = Review.objects.filter(property=prop).aggregate(avg=Avg("rating"))
    return round(result["avg"], 1) if result["avg"] else None
