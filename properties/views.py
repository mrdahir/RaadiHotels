from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from .models import Property


def property_list(request):
    qs = Property.objects.filter(is_active=True).select_related("host").order_by("-created_at")
    paginator = Paginator(qs, 12)
    page_number = request.GET.get("page") or 1
    page_obj = paginator.get_page(page_number)

    context = {"page_obj": page_obj, "properties": page_obj.object_list}
    if getattr(request, "htmx", False):
        return render(request, "properties/partials/cards.html", context)
    return render(request, "properties/list.html", context)


def property_detail(request, slug):
    prop = get_object_or_404(
        Property.objects.filter(is_active=True).select_related("host").prefetch_related("property_amenities__amenity"),
        slug=slug,
    )
    return render(request, "properties/detail.html", {"property": prop})
