from django.contrib import admin
from .models import Booking, CancellationPolicy


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "property", "guest", "check_in", "check_out", "status", "total_amount")
    list_filter = ("status",)
    search_fields = ("idempotency_key", "guest__email")


@admin.register(CancellationPolicy)
class CancellationPolicyAdmin(admin.ModelAdmin):
    list_display = ("name", "days_before_checkin", "refund_percent")
