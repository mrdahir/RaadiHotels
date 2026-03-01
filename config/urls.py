from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from django.views.static import serve as static_serve
import os

urlpatterns = [
    path(
        "sw.js",
        static_serve,
        {"document_root": settings.STATICFILES_DIRS[0], "path": "sw.js"},
        name="service_worker",
    ),
    path("admin/", admin.site.urls),
    path("health/", include("core.urls")),
    path("offline/", include("core.urls_offline")),
    path("", include("core.urls_main")),
    path("accounts/", include("accounts.urls")),
    path("properties/", include("properties.urls")),
    path("host/", include("properties.urls_host")),
    path("bookings/", include("bookings.urls")),
    path("payments/", include("payments.urls")),
    path("reviews/", include("reviews.urls")),
    path("search/", include("search.urls")),
    path("notifications/", include("notifications.urls")),
    path("messages/", include("messaging.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
