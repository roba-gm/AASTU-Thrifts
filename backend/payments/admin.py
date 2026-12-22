from django.contrib import admin
from .models import AuditLog, Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "order",
        "payment_method",
        "amount",
        "transaction_reference",
        "payment_status",
        "verified_by",
        "verified_at",
        "created_at",
    )
    list_filter = ("payment_status", "payment_method", "created_at")
    search_fields = ("order__order_number", "transaction_reference")
    readonly_fields = ("created_at", "updated_at", "verified_at")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "target_type", "target_id", "actor", "telegram_admin_id", "created_at")
    list_filter = ("action", "target_type", "created_at")
    readonly_fields = ("actor", "telegram_admin_id", "action", "target_type", "target_id", "details", "created_at")
