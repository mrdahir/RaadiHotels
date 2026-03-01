"""
Search: PostgreSQL full-text search with search_vector trigger.
"""
from django.db import models
from django.contrib.postgres.search import SearchVectorField
from django.contrib.postgres.indexes import GinIndex


class PropertySearch(models.Model):
    """
    Denormalized search row per property with search_vector updated by trigger.
    Alternatively use a generated column / trigger on properties_property.
    """
    property_id = models.UUIDField(unique=True)
    search_vector = SearchVectorField(null=True)

    class Meta:
        db_table = "search_property_search"
        indexes = [GinIndex(fields=["search_vector"])]
