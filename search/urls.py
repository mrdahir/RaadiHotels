from django.urls import path
from . import views

urlpatterns = [
    path("", views.search, name="search"),
    path("suggest/", views.search_suggest, name="search_suggest"),
    path("availability/<uuid:property_id>/", views.availability_check, name="availability_check"),
]
