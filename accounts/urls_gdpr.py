from django.urls import path
from . import gdpr_views

urlpatterns = [
    path("", gdpr_views.request_delete_account, name="gdpr_delete_account"),
]
