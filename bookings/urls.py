from django.urls import path
from . import views

urlpatterns = [
    path("create/", views.booking_create, name="booking_create"),
    path("<uuid:pk>/", views.booking_detail, name="booking_detail"),
    path("<uuid:pk>/cancel/", views.booking_cancel, name="booking_cancel"),
    path("<uuid:pk>/confirm/", views.booking_confirm, name="booking_confirm"),
]
