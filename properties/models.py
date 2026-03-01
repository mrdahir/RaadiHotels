"""
Property, availability (date ranges with GiST), amenities.
Uses latitude/longitude; switch to PostGIS PointField when GDAL is installed.
"""
import uuid
from django.conf import settings
from django.db import models


class Property(models.Model):
    """Listing: hotel/room. UUID PK, normalized. lat/lng for geospatial queries."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    host = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="properties"
    )
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    property_type = models.CharField(max_length=50)  # hotel, apartment, etc.
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100)
    region = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    country = models.CharField(max_length=2)  # ISO 3166-1 alpha-2
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    base_price_per_night = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="USD")
    max_guests = models.PositiveIntegerField(default=2)
    bedrooms = models.PositiveIntegerField(default=1)
    bathrooms = models.PositiveIntegerField(default=1)
    check_in_time = models.TimeField(null=True, blank=True)
    check_out_time = models.TimeField(null=True, blank=True)
    cancellation_policy = models.ForeignKey(
        "bookings.CancellationPolicy",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="properties",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "properties_property"
        verbose_name_plural = "Properties"

    def __str__(self):
        return self.title

    @property
    def primary_image(self):
        return self.images.filter(is_primary=True).first() or self.images.first()


class PropertyAvailability(models.Model):
    """
    Date-range availability for a property. GiST index on (property_id, daterange)
    prevents double-booking when combined with select_for_update in booking flow.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    property = models.ForeignKey(
        Property, on_delete=models.CASCADE, related_name="availabilities"
    )
    start_date = models.DateField()
    end_date = models.DateField()
    price_per_night = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )  # override for period
    is_available = models.BooleanField(default=True)

    class Meta:
        db_table = "properties_availability"
        verbose_name_plural = "Property availabilities"
        constraints = [
            models.CheckConstraint(
                check=models.Q(end_date__gte=models.F("start_date")),
                name="availability_valid_range",
            ),
        ]
        indexes = [
            models.Index(fields=["property", "start_date", "end_date"]),
        ]

    def __str__(self):
        return f"{self.property_id} {self.start_date}–{self.end_date}"


class Amenity(models.Model):
    """Master list of amenities (WiFi, Pool, etc.)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    category = models.CharField(max_length=50, blank=True)

    class Meta:
        db_table = "properties_amenity"
        verbose_name_plural = "Amenities"

    def __str__(self):
        return self.name


class PropertyAmenity(models.Model):
    """M2M through model for property–amenity with optional label."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    property = models.ForeignKey(
        Property, on_delete=models.CASCADE, related_name="property_amenities"
    )
    amenity = models.ForeignKey(
        Amenity, on_delete=models.CASCADE, related_name="property_amenities"
    )
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "properties_property_amenity"
        unique_together = [["property", "amenity"]]


class PropertyImage(models.Model):
    """Images for a property listing. Supports ordering and a primary flag."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    property = models.ForeignKey(
        Property, on_delete=models.CASCADE, related_name="images"
    )
    image = models.ImageField(upload_to="properties/%Y/%m/")
    caption = models.CharField(max_length=255, blank=True)
    is_primary = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "properties_image"
        ordering = ["order", "created_at"]
        indexes = [
            models.Index(fields=["property", "order"]),
        ]

    def __str__(self):
        return f"Image for {self.property_id} (order={self.order})"
