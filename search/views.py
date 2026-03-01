from django.shortcuts import render
from django.views.decorators.http import require_GET
from django.views.decorators.cache import cache_page
from django_ratelimit.decorators import ratelimit
from .services import SearchService


@require_GET
@ratelimit(key="ip", rate="60/m", method="GET")
def search(request):
    q = request.GET.get("q", "").strip()
    city = request.GET.get("city", "").strip()
    check_in = request.GET.get("check_in")
    check_out = request.GET.get("check_out")
    amenities = request.GET.getlist("amenity")
    results = SearchService.search(
        q=q or None,
        city=city or None,
        check_in=check_in or None,
        check_out=check_out or None,
        amenity_slugs=amenities or None,
    )
    facets = SearchService.amenity_facet_counts(queryset=results)
    return render(
        request,
        "search/results.html",
        {"results": results, "facets": facets, "query": q, "city": city},
    )


@require_GET
@ratelimit(key="ip", rate="120/m", method="GET")
def search_suggest(request):
    """HTMX live search suggestions (debounced on client)."""
    q = request.GET.get("q", "").strip()[:100]
    if not q:
        return render(request, "search/partials/suggestions.html", {"results": []})
    results = SearchService.search(q=q)[:8]
    return render(
        request,
        "search/partials/suggestions.html",
        {"results": results, "query": q},
    )


@require_GET
@ratelimit(key="ip", rate="30/m", method="GET")
def availability_check(request, property_id):
    """HTMX: check availability for dates; return partial for hx-swap."""
    from properties.models import Property
    from django.shortcuts import get_object_or_404

    prop = get_object_or_404(Property, pk=property_id)
    check_in = request.GET.get("check_in")
    check_out = request.GET.get("check_out")
    available = False
    if check_in and check_out:
        from datetime import datetime
        try:
            start = datetime.fromisoformat(check_in).date()
            end = datetime.fromisoformat(check_out).date()
            available = prop.availabilities.filter(
                start_date__lte=start,
                end_date__gte=end,
                is_available=True,
            ).exists()
        except (ValueError, TypeError):
            pass
    return render(
        request,
        "search/partials/availability_result.html",
        {"property": prop, "available": available, "check_in": check_in, "check_out": check_out},
    )
