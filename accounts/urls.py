from django.urls import path, include

urlpatterns = [
    path("", include("django.contrib.auth.urls")),
    path("register/", include("accounts.urls_register")),
    path("dashboard/", include("accounts.urls_dashboard")),
    path("gdpr/delete/", include("accounts.urls_gdpr")),
]
