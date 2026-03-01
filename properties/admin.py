from django.contrib import admin
from .models import Property, PropertyAvailability, Amenity, PropertyAmenity, PropertyImage


class PropertyImageInline(admin.TabularInline):
    model = PropertyImage
    extra = 1
    fields = ("image", "caption", "is_primary", "order")


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ("title", "host", "city", "base_price_per_night", "is_active")
    list_filter = ("is_active", "property_type")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [PropertyImageInline]


@admin.register(PropertyImage)
class PropertyImageAdmin(admin.ModelAdmin):
    list_display = ("property", "is_primary", "order", "created_at")


@admin.register(PropertyAvailability)
class PropertyAvailabilityAdmin(admin.ModelAdmin):
    list_display = ("property", "start_date", "end_date", "price_per_night", "is_available")


@admin.register(Amenity)
class AmenityAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "category")


@admin.register(PropertyAmenity)
class PropertyAmenityAdmin(admin.ModelAdmin):
    list_display = ("property", "amenity", "notes")
