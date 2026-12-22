from decimal import Decimal
from django.conf import settings
from django.db import models
from products.models import Product


class Order(models.Model):
    PAYMENT_BANK_TRANSFER = "bank_transfer"
    PAYMENT_TELEBIRR = "telebirr"
    PAYMENT_METHOD_CHOICES = (
        (PAYMENT_BANK_TRANSFER, "Bank Transfer"),
        (PAYMENT_TELEBIRR, "Telebirr"),
    )

    FULFILLMENT_DELIVERY = "campus_delivery"
    FULFILLMENT_PICKUP = "campus_pickup"
    FULFILLMENT_CHOICES = (
        (FULFILLMENT_DELIVERY, "Campus Delivery (Free)"),
        (FULFILLMENT_PICKUP, "Campus Pickup (Free)"),
    )

    STATUS_PENDING_PAYMENT = "pending_payment"
    STATUS_PAYMENT_SUBMITTED = "payment_submitted"
    STATUS_CONFIRMED = "confirmed"
    STATUS_PREPARING = "preparing"
    STATUS_READY_FOR_PICKUP = "ready_for_pickup"
    STATUS_OUT_FOR_DELIVERY = "out_for_delivery"
    STATUS_COMPLETED = "completed"
    STATUS_CANCELLED = "cancelled"
    ORDER_STATUS_CHOICES = (
        (STATUS_PENDING_PAYMENT, "Pending Payment"),
        (STATUS_PAYMENT_SUBMITTED, "Payment Submitted"),
        (STATUS_CONFIRMED, "Confirmed"),
        (STATUS_PREPARING, "Preparing"),
        (STATUS_READY_FOR_PICKUP, "Ready for Pickup"),
        (STATUS_OUT_FOR_DELIVERY, "Out for Delivery"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_CANCELLED, "Cancelled"),
    )

    order_number = models.CharField(max_length=32, unique=True, db_index=True)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="orders",
        on_delete=models.PROTECT,
    )
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default=PAYMENT_TELEBIRR)
    fulfillment_method = models.CharField(
        max_length=20,
        choices=FULFILLMENT_CHOICES,
        default=FULFILLMENT_DELIVERY,
    )
    campus_location = models.CharField(max_length=255)
    customer_name = models.CharField(max_length=150)
    customer_phone = models.CharField(max_length=30)
    additional_notes = models.TextField(blank=True)
    order_status = models.CharField(
        max_length=30,
        choices=ORDER_STATUS_CHOICES,
        default=STATUS_PENDING_PAYMENT,
        db_index=True,
    )
    reserved_until = models.DateTimeField(null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["customer", "created_at"]),
            models.Index(fields=["order_status", "reserved_until"]),
        ]

    def __str__(self) -> str:
        return f"{self.order_number} ({self.get_order_status_display()})"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, related_name="order_items", on_delete=models.PROTECT)
    product_name_snapshot = models.CharField(max_length=200)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    @property
    def line_total(self) -> Decimal:
        return self.unit_price * self.quantity

    def __str__(self) -> str:
        return f"{self.product_name_snapshot} x{self.quantity}"
