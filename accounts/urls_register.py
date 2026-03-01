from django.urls import path
from . import views_register

urlpatterns = [
    path("", views_register.register, name="register"),
]
