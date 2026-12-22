import os
from io import BytesIO
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from PIL import Image
from rest_framework.exceptions import PermissionDenied, ValidationError

from notifications.services import notify_payment_submitted
from orders.models import Order
from products.models import Product
from .models import AuditLog, Payment


def validate_receipt_file(uploaded_file) -> None:
    if not uploaded_file:
        raise ValidationError({"payment_screenshot": "Payment screenshot is required."})

    max_size = getattr(settings, "MAX_PAYMENT_RECEIPT_SIZE_BYTES", 5 * 1024 * 1024)
    if uploaded_file.size > max_size:
        raise ValidationError({"payment_screenshot": "Receipt image must be 5 MB or smaller."})

    ext = os.path.splitext(uploaded_file.name)[1].lower()
    allowed_exts = getattr(settings, "ALLOWED_IMAGE_EXTENSIONS", {".jpg", ".jpeg", ".png", ".webp"})
    if ext not in allowed_exts:
        raise ValidationError({"payment_screenshot": "Only JPG, JPEG, PNG, and WEBP images are allowed."})

    try:
        raw = uploaded_file.read()
        uploaded_file.seek(0)
        img = Image.open(BytesIO(raw))
        img.verify()
    except Exception:
        raise ValidationError({"payment_screenshot": "Uploaded file is not a valid image."})


@transaction.atomic
def submit_payment_proof(
    *,
    user,
    order_id: int,
    payment_method: str,
    payment_screenshot,
    transaction_reference: str = "",
) -> Payment:
    validate_receipt_file(payment_screenshot)

    try:
        order = Order.objects.select_for_update().get(pk=order_id)
    except Order.DoesNotExist:
        raise ValidationError({"order": "Order not found."})

    if order.customer_id != user.id and not getattr(user, "is_store_admin", False):
        raise PermissionDenied("You cannot submit payment for another customer's order.")

    if order.order_status == Order.STATUS_CANCELLED:
        raise ValidationError({"order": "This order has been cancelled."})

    existing_payment = Payment.objects.filter(order=order).first()
    if existing_payment and existing_payment.payment_status == Payment.STATUS_VERIFIED:
        raise ValidationError({"order": "Payment for this order has already been verified."})

    # Always use the backend-calculated order.total_amount (never trust frontend-supplied amount).
    if existing_payment:
        existing_payment.payment_method = payment_method
        existing_payment.amount = order.total_amount
        existing_payment.transaction_reference = transaction_reference.strip()
        existing_payment.payment_screenshot = payment_screenshot
        existing_payment.payment_status = Payment.STATUS_VERIFICATION_PENDING
        existing_payment.rejection_reason = ""
        existing_payment.save()
        payment = existing_payment
    else:
        payment = Payment.objects.create(
            order=order,
            payment_method=payment_method,
            amount=order.total_amount,
            transaction_reference=transaction_reference.strip(),
            payment_screenshot=payment_screenshot,
            payment_status=Payment.STATUS_VERIFICATION_PENDING,
        )

    order.payment_method = payment_method
    order.order_status = Order.STATUS_PAYMENT_SUBMITTED
    order.save(update_fields=["payment_method", "order_status", "updated_at"])

    transaction.on_commit(lambda: notify_payment_submitted(payment))
    return payment


@transaction.atomic
def verify_payment(payment_id: int, actor=None, telegram_admin_id: int | None = None) -> Payment:
    try:
        payment = Payment.objects.select_for_update().select_related("order").get(pk=payment_id)
    except Payment.DoesNotExist:
        raise ValidationError({"detail": "Payment not found."})

    if payment.payment_status == Payment.STATUS_VERIFIED:
        raise ValidationError({"detail": "This payment has already been verified."})
    if payment.payment_status == Payment.STATUS_REFUNDED:
        raise ValidationError({"detail": "Cannot verify a refunded payment."})

    order = Order.objects.select_for_update().get(pk=payment.order_id)
    if order.order_status == Order.STATUS_CANCELLED:
        raise ValidationError({"detail": "Cannot verify payment for a cancelled order."})

    payment.payment_status = Payment.STATUS_VERIFIED
    payment.verified_by = actor if getattr(actor, "_meta", None) else None
    payment.verified_by_telegram_id = telegram_admin_id
    payment.verified_at = timezone.now()
    payment.rejection_reason = ""
    payment.save(
        update_fields=[
            "payment_status",
            "verified_by",
            "verified_by_telegram_id",
            "verified_at",
            "rejection_reason",
            "updated_at",
        ]
    )

    order.order_status = Order.STATUS_CONFIRMED
    order.save(update_fields=["order_status", "updated_at"])

    # Mark reserved products with 0 remaining stock as sold
    for item in order.items.select_related("product").all():
        product = Product.objects.select_for_update().get(pk=item.product_id)
        if product.stock_quantity == 0:
            product.availability_status = Product.STATUS_SOLD
            product.save(update_fields=["availability_status", "updated_at"])

    AuditLog.objects.create(
        actor=actor if getattr(actor, "_meta", None) else None,
        telegram_admin_id=telegram_admin_id,
        action="payment_verified",
        target_type="Payment",
        target_id=str(payment.id),
        details={"order_number": order.order_number, "amount": str(payment.amount)},
    )
    return payment


@transaction.atomic
def reject_payment(
    payment_id: int,
    reason: str = "",
    actor=None,
    telegram_admin_id: int | None = None,
) -> Payment:
    try:
        payment = Payment.objects.select_for_update().select_related("order").get(pk=payment_id)
    except Payment.DoesNotExist:
        raise ValidationError({"detail": "Payment not found."})

    if payment.payment_status == Payment.STATUS_VERIFIED:
        raise ValidationError({"detail": "Cannot reject an already verified payment."})

    order = Order.objects.select_for_update().get(pk=payment.order_id)

    payment.payment_status = Payment.STATUS_REJECTED
    payment.verified_by = actor if getattr(actor, "_meta", None) else None
    payment.verified_by_telegram_id = telegram_admin_id
    payment.verified_at = timezone.now()
    payment.rejection_reason = (reason or "Payment could not be verified in bank or Telebirr records.").strip()
    payment.save(
        update_fields=[
            "payment_status",
            "verified_by",
            "verified_by_telegram_id",
            "verified_at",
            "rejection_reason",
            "updated_at",
        ]
    )

    if order.order_status != Order.STATUS_CANCELLED:
        order.order_status = Order.STATUS_PENDING_PAYMENT
        order.save(update_fields=["order_status", "updated_at"])

    AuditLog.objects.create(
        actor=actor if getattr(actor, "_meta", None) else None,
        telegram_admin_id=telegram_admin_id,
        action="payment_rejected",
        target_type="Payment",
        target_id=str(payment.id),
        details={"order_number": order.order_number, "reason": payment.rejection_reason},
    )
    return payment
