from django.urls import path
from . import views

urlpatterns = [
    path("", views.inbox, name="inbox"),
    path("create/", views.thread_create, name="thread_create"),
    path("<uuid:pk>/", views.thread_detail, name="thread_detail"),
    path("<uuid:pk>/send/", views.send_message, name="send_message"),
]
