from django.urls import path
from django.shortcuts import render

urlpatterns = [
    path("", lambda r: render(r, "core/offline.html"), name="offline"),
]
