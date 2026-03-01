"""
Host property management CRUD.
Requires authenticated user with host role.
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.views.decorators.http import require_POST

from .models import Property, PropertyAvailability, PropertyImage
from .forms import PropertyForm, AvailabilityForm, PropertyImageForm


def host_required(view_func):
    """Decorator: user must be authenticated and have host or admin role."""
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_host and not request.user.is_staff:
            messages.error(request, "You need a host account to access this page.")
            return redirect("home")
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    wrapper.__doc__ = view_func.__doc__
    return wrapper


def _save_uploaded_images(request, prop):
    """Process image files from the request and attach to the property."""
    files = request.FILES.getlist("images")
    if not files:
        return
    order = prop.images.count()
    for f in files:
        PropertyImage.objects.create(
            property=prop,
            image=f,
            is_primary=(order == 0 and not prop.images.filter(is_primary=True).exists()),
            order=order,
        )
        order += 1


@host_required
def host_property_list(request):
    """List all properties owned by the current host."""
    qs = (
        Property.objects.filter(host=request.user)
        .prefetch_related("images", "bookings")
        .order_by("-created_at")
    )
    paginator = Paginator(qs, 10)
    page_obj = paginator.get_page(request.GET.get("page", 1))
    return render(
        request,
        "properties/host/list.html",
        {"page_obj": page_obj, "properties": page_obj.object_list},
    )


@host_required
def host_property_create(request):
    """Create a new property listing with optional images."""
    if request.method == "POST":
        form = PropertyForm(request.POST, host=request.user)
        if form.is_valid():
            with transaction.atomic():
                prop = form.save()
                _save_uploaded_images(request, prop)
            messages.success(request, f'"{prop.title}" created successfully.')
            return redirect("host_property_edit", pk=prop.pk)
    else:
        form = PropertyForm(host=request.user)
    return render(request, "properties/host/form.html", {"form": form, "editing": False})


@host_required
def host_property_edit(request, pk):
    """Edit an existing property."""
    prop = get_object_or_404(Property, pk=pk, host=request.user)
    if request.method == "POST":
        form = PropertyForm(request.POST, instance=prop, host=request.user)
        if form.is_valid():
            with transaction.atomic():
                form.save()
                _save_uploaded_images(request, prop)
            messages.success(request, "Property updated.")
            return redirect("host_property_edit", pk=prop.pk)
    else:
        form = PropertyForm(instance=prop, host=request.user)
    images = prop.images.all()
    return render(
        request,
        "properties/host/form.html",
        {"form": form, "property": prop, "images": images, "editing": True},
    )


@host_required
@require_POST
def host_property_toggle(request, pk):
    """Activate / deactivate a listing."""
    prop = get_object_or_404(Property, pk=pk, host=request.user)
    prop.is_active = not prop.is_active
    prop.save(update_fields=["is_active", "updated_at"])
    status = "activated" if prop.is_active else "deactivated"
    messages.success(request, f'"{prop.title}" {status}.')
    return redirect("host_property_list")


@host_required
def host_availability(request, pk):
    """Manage availability date ranges for a property."""
    prop = get_object_or_404(Property, pk=pk, host=request.user)
    if request.method == "POST":
        form = AvailabilityForm(request.POST)
        if form.is_valid():
            avail = form.save(commit=False)
            avail.property = prop
            avail.save()
            messages.success(request, "Availability added.")
            if getattr(request, "htmx", False):
                avails = prop.availabilities.order_by("start_date")
                return render(
                    request,
                    "properties/host/partials/availability_rows.html",
                    {"availabilities": avails, "property": prop},
                )
            return redirect("host_availability", pk=prop.pk)
    else:
        form = AvailabilityForm()
    avails = prop.availabilities.order_by("start_date")
    return render(
        request,
        "properties/host/availability.html",
        {"form": form, "property": prop, "availabilities": avails},
    )


@host_required
@require_POST
def host_availability_delete(request, pk, avail_pk):
    """Delete an availability row."""
    prop = get_object_or_404(Property, pk=pk, host=request.user)
    avail = get_object_or_404(PropertyAvailability, pk=avail_pk, property=prop)
    avail.delete()
    messages.success(request, "Availability removed.")
    if getattr(request, "htmx", False):
        avails = prop.availabilities.order_by("start_date")
        return render(
            request,
            "properties/host/partials/availability_rows.html",
            {"availabilities": avails, "property": prop},
        )
    return redirect("host_availability", pk=prop.pk)


@host_required
def host_images(request, pk):
    """Manage images for a property."""
    prop = get_object_or_404(Property, pk=pk, host=request.user)
    if request.method == "POST":
        files = request.FILES.getlist("images")
        if files:
            order = prop.images.count()
            for f in files:
                PropertyImage.objects.create(
                    property=prop,
                    image=f,
                    is_primary=(order == 0),
                    order=order,
                )
                order += 1
            messages.success(request, f"{len(files)} image(s) uploaded.")
        if getattr(request, "htmx", False):
            images = prop.images.all()
            return render(
                request,
                "properties/host/partials/image_grid.html",
                {"images": images, "property": prop},
            )
        return redirect("host_images", pk=prop.pk)
    images = prop.images.all()
    return render(
        request,
        "properties/host/images.html",
        {"property": prop, "images": images},
    )


@host_required
@require_POST
def host_image_delete(request, pk, image_pk):
    """Delete a property image."""
    prop = get_object_or_404(Property, pk=pk, host=request.user)
    img = get_object_or_404(PropertyImage, pk=image_pk, property=prop)
    img.delete()
    if getattr(request, "htmx", False):
        images = prop.images.all()
        return render(
            request,
            "properties/host/partials/image_grid.html",
            {"images": images, "property": prop},
        )
    return redirect("host_images", pk=prop.pk)


@host_required
@require_POST
def host_image_set_primary(request, pk, image_pk):
    """Set an image as the primary image."""
    prop = get_object_or_404(Property, pk=pk, host=request.user)
    with transaction.atomic():
        prop.images.update(is_primary=False)
        prop.images.filter(pk=image_pk).update(is_primary=True)
    if getattr(request, "htmx", False):
        images = prop.images.all()
        return render(
            request,
            "properties/host/partials/image_grid.html",
            {"images": images, "property": prop},
        )
    return redirect("host_images", pk=prop.pk)
