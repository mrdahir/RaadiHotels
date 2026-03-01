from django.urls import path
from . import views_main as main_views

urlpatterns = [
    path("", main_views.home, name="home"),
]
