"""
Search service: SQLite-compatible search with ranked Q-object queries.
Uses annotate(score=Case/When) for title>description>city ranking.

PostgreSQL migration notes:
  - Replace icontains with SearchVector + SearchQuery + TrigramSimilarity
  - Use GIN index on search_vector for near-instant FTS
  - Add pg_trgm extension for fuzzy matching
  - Switch to SearchRank for ordering instead of Case/When scoring
"""
from django.db.models import Case, Count, IntegerField, Q, Value, When
from properties.models import Amenity, Property, PropertyAmenity


class SearchService:
    @staticmethod
    def search(
        q=None,
        city=None,
        check_in=None,
        check_out=None,
        amenity_slugs=None,
        min_price=None,
        max_price=None,
        guests=None,
        property_type=None,
    ):
        queryset = Property.objects.filter(is_active=True).select_related("host")

        if q:
            queryset = queryset.filter(
                Q(title__icontains=q)
                | Q(description__icontains=q)
                | Q(city__icontains=q)
                | Q(country__icontains=q)
            ).annotate(
                relevance=Case(
                    When(title__icontains=q, then=Value(3)),
                    When(city__icontains=q, then=Value(2)),
                    When(description__icontains=q, then=Value(1)),
                    default=Value(0),
                    output_field=IntegerField(),
                )
            )
        else:
            queryset = queryset.annotate(
                relevance=Value(0, output_field=IntegerField())
            )

        if city:
            queryset = queryset.filter(city__icontains=city)

        if property_type:
            queryset = queryset.filter(property_type__iexact=property_type)

        if min_price is not None:
            queryset = queryset.filter(base_price_per_night__gte=min_price)

        if max_price is not None:
            queryset = queryset.filter(base_price_per_night__lte=max_price)

        if guests is not None:
            queryset = queryset.filter(max_guests__gte=guests)

        if amenity_slugs:
            for slug in amenity_slugs:
                queryset = queryset.filter(
                    property_amenities__amenity__slug=slug
                ).distinct()

        if check_in and check_out:
            queryset = queryset.filter(
                availabilities__start_date__lt=check_out,
                availabilities__end_date__gt=check_in,
                availabilities__is_available=True,
            ).distinct()

        return queryset.order_by("-relevance", "-created_at")

    @staticmethod
    def amenity_facet_counts(queryset=None):
        """Return amenity slug -> count for faceted search."""
        if queryset is None:
            base = PropertyAmenity.objects
        else:
            base = PropertyAmenity.objects.filter(property__in=queryset)
        return (
            base.values("amenity__slug", "amenity__name")
            .annotate(count=Count("property", distinct=True))
            .order_by("-count")
        )
