from django import forms
from django.utils.text import slugify
from .models import Property, PropertyAvailability, PropertyImage, Amenity, PropertyAmenity


class PropertyForm(forms.ModelForm):
    """Create / edit a property listing."""

    amenities = forms.ModelMultipleChoiceField(
        queryset=Amenity.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
    )

    class Meta:
        model = Property
        fields = [
            "title",
            "description",
            "property_type",
            "address_line1",
            "address_line2",
            "city",
            "region",
            "postal_code",
            "country",
            "base_price_per_night",
            "currency",
            "max_guests",
            "bedrooms",
            "bathrooms",
            "check_in_time",
            "check_out_time",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "check_in_time": forms.TimeInput(attrs={"type": "time"}),
            "check_out_time": forms.TimeInput(attrs={"type": "time"}),
        }

    def __init__(self, *args, **kwargs):
        self.host = kwargs.pop("host", None)
        instance = kwargs.get("instance")
        initial = kwargs.get("initial", {})
        if instance and instance.pk:
            initial["amenities"] = instance.property_amenities.values_list(
                "amenity_id", flat=True
            )
            kwargs["initial"] = initial
        super().__init__(*args, **kwargs)

    def save(self, commit=True):
        instance = super().save(commit=False)
        if self.host:
            instance.host = self.host
        if not instance.slug:
            base = slugify(instance.title)
            slug = base
            n = 1
            while Property.objects.filter(slug=slug).exclude(pk=instance.pk).exists():
                slug = f"{base}-{n}"
                n += 1
            instance.slug = slug
        if commit:
            instance.save()
            self._save_amenities(instance)
        return instance

    def _save_amenities(self, instance):
        selected = set(self.cleaned_data.get("amenities", []))
        existing = set(
            PropertyAmenity.objects.filter(property=instance).values_list(
                "amenity_id", flat=True
            )
        )
        to_add = selected - {a.pk for a in existing if isinstance(a, Amenity)}
        selected_ids = {a.pk for a in selected}
        PropertyAmenity.objects.filter(property=instance).exclude(
            amenity_id__in=selected_ids
        ).delete()
        for amenity in selected:
            PropertyAmenity.objects.get_or_create(
                property=instance, amenity=amenity
            )


class AvailabilityForm(forms.ModelForm):
    """Add / edit availability date ranges."""

    class Meta:
        model = PropertyAvailability
        fields = ["start_date", "end_date", "price_per_night", "is_available"]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start_date")
        end = cleaned.get("end_date")
        if start and end and end < start:
            raise forms.ValidationError("End date must be on or after start date.")
        return cleaned


class PropertyImageForm(forms.ModelForm):
    """Upload a single image."""

    class Meta:
        model = PropertyImage
        fields = ["image", "caption", "is_primary", "order"]
