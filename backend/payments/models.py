from decimal import Decimal
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models
from orders.models import Order

private_receipt_storage = FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


class Payment(models.Model):
    STATUS_AWAITING_PAYMENT = "awaiting_payment"
    STATUS_VERIFICATION_PENDING = "verification_pending"
    STATUS_VERIFIED = "verified"
    STATUS_REJECTED = "rejected"
    STATUS_REFUNDED = "refunded"
    PAYMENT_STATUS_CHOICES = (
        (STATUS_AWAITING_PAYMENT, "Awaiting Payment"),
        (STATUS_VERIFICATION_PENDING, "Verification Pending"),
        (STATUS_VERIFIED, "Verified"),
        (STATUS_REJECTED, "Rejected"),
        (STATUS_REFUNDED, "Refunded"),
    )

    order = models.OneToOneField(Order, related_name="payment", on_delete=models.CASCADE)
    payment_method = models.CharField(max_length=20, choices=Order.PAYMENT_METHOD_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    transaction_reference = models.CharField(max_length=120, blank=True)
    payment_screenshot = models.FileField(
        upload_to="receipts/%Y/%m/",
        storage=private_receipt_storage,
    )
    payment_status = models.CharField(
        max_length=30,
        choices=PAYMENT_STATUS_CHOICES,
        default=STATUS_VERIFICATION_PENDING,
        db_index=True,
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        related_name="verified_payments",
        on_delete=models.SET_NULL,
    )
    verified_by_telegram_id = models.BigIntegerField(null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Payment for {self.order.order_number} ({self.get_payment_status_display()})"


class AuditLog(models.Model):
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        related_name="audit_logs",
        on_delete=models.SET_NULL,
    )
    telegram_admin_id = models.BigIntegerField(null=True, blank=True)
    action = models.CharField(max_length=100, db_index=True)
    target_type = models.CharField(max_length=50)
    target_id = models.CharField(max_length=64)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.action} on {self.target_type}:{self.target_id}"
