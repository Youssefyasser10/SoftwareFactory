from django.contrib import admin
from .models import Order, Payment, FreeServiceRequest


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "customer",
        "program",
        "total_price",
        "status",
        "created_at",
    )

    list_filter = ("status", "created_at")
    search_fields = ("program", "customer__username")
    list_editable = ("status",)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "order",
        "payment_type",
        "amount",
        "payment_method",
        "status",
    )

    list_filter = ("payment_type", "status", "payment_method")


@admin.register(FreeServiceRequest)
class FreeServiceRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "service_type", "status", "created_at")
    list_filter = ("status", "service_type")
