import uuid
from datetime import timedelta
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from accounts.models import normalize_phone_number, validate_phone_number
from notifications.services import notify_new_order
from products.models import Product
from store_settings.models import StoreSettings
from .models import Order, OrderItem


def _generate_order_number() -> str:
    date_part = timezone.localdate().strftime("%Y%m%d")
    suffix = uuid.uuid4().hex[:6].upper()
    return f"AT-{date_part}-{suffix}"


def _restore_order_inventory(order: Order) -> None:
    items = order.items.select_related("product").all()
    product_ids = [item.product_id for item in items]
    products = {p.id: p for p in Product.objects.select_for_update().filter(id__in=product_ids)}
    for item in items:
        product = products.get(item.product_id)
        if not product:
            continue
        product.stock_quantity += item.quantity
        if product.stock_quantity > 0 and product.availability_status in (
            Product.STATUS_RESERVED,
            Product.STATUS_SOLD,
        ):
            product.availability_status = Product.STATUS_AVAILABLE
        product.save(update_fields=["stock_quantity", "availability_status", "updated_at"])


@transaction.atomic
def release_expired_reservations() -> int:
    now = timezone.now()
    expired_orders = (
        Order.objects.select_for_update()
        .filter(
            order_status=Order.STATUS_PENDING_PAYMENT,
            reserved_until__isnull=False,
            reserved_until__lt=now,
        )
    )
    count = 0
    for order in expired_orders:
        _restore_order_inventory(order)
        order.order_status = Order.STATUS_CANCELLED
        order.save(update_fields=["order_status", "updated_at"])
        count += 1
    return count


@transaction.atomic
def create_order_from_cart(
    *,
    user,
    customer_name: str,
    customer_phone: str,
    campus_location: str,
    fulfillment_method: str,
    payment_method: str,
    additional_notes: str = "",
) -> Order:
    release_expired_reservations()

    from cart.models import Cart

    try:
        validate_phone_number(customer_phone)
    except Exception as exc:
        raise ValidationError({"customer_phone": str(exc)})
    normalized_phone = normalize_phone_number(customer_phone)

    cart = Cart.objects.filter(customer=user).first()
    if not cart or not cart.items.exists():
        raise ValidationError({"detail": "Your cart is empty."})

    cart_items = list(cart.items.select_related("product").order_by("product_id"))
    product_ids = [ci.product_id for ci in cart_items]
    locked_products = {
        p.id: p for p in Product.objects.select_for_update().filter(id__in=product_ids).order_by("id")
    }

    subtotal = Decimal("0.00")
    order_items_to_create = []

    for ci in cart_items:
        product = locked_products.get(ci.product_id)
        if not product or not product.is_purchasable:
            raise ValidationError(
                {"detail": f"'{ci.product.name}' is no longer available."}
            )
        if ci.quantity > product.stock_quantity:
            raise ValidationError(
                {"detail": f"Only {product.stock_quantity} unit(s) of '{product.name}' available."}
            )

        line_price = product.price * ci.quantity
        subtotal += line_price
        order_items_to_create.append((product, ci.quantity))

    # Reserve inventory atomically
    for product, qty in order_items_to_create:
        product.stock_quantity -= qty
        if product.stock_quantity <= 0:
            product.stock_quantity = 0
            product.availability_status = Product.STATUS_RESERVED
        product.save(update_fields=["stock_quantity", "availability_status", "updated_at"])

    store = StoreSettings.get_solo()
    reserved_until = timezone.now() + timedelta(minutes=store.reservation_duration_minutes)

    order = Order.objects.create(
        order_number=_generate_order_number(),
        customer=user,
        subtotal=subtotal,
        total_amount=subtotal,  # Campus delivery within AASTU is free; no delivery fee added.
        payment_method=payment_method,
        fulfillment_method=fulfillment_method,
        campus_location=campus_location.strip(),
        customer_name=customer_name.strip(),
        customer_phone=normalized_phone,
        additional_notes=additional_notes.strip(),
        order_status=Order.STATUS_PENDING_PAYMENT,
        reserved_until=reserved_until,
    )

    for product, qty in order_items_to_create:
        OrderItem.objects.create(
            order=order,
            product=product,
            product_name_snapshot=product.name,
            unit_price=product.price,
            quantity=qty,
        )

    cart.items.all().delete()

    transaction.on_commit(lambda: notify_new_order(order))
    return order


@transaction.atomic
def update_order_status(order: Order, new_status: str, actor=None, telegram_admin_id: int | None = None) -> Order:
    valid_statuses = {choice[0] for choice in Order.ORDER_STATUS_CHOICES}
    if new_status not in valid_statuses:
        raise ValidationError({"order_status": "Invalid order status."})

    locked_order = Order.objects.select_for_update().get(pk=order.pk)
    previous_status = locked_order.order_status
    if previous_status == new_status:
        return locked_order

    if new_status == Order.STATUS_CANCELLED and previous_status != Order.STATUS_CANCELLED:
        _restore_order_inventory(locked_order)

    locked_order.order_status = new_status
    locked_order.save(update_fields=["order_status", "updated_at"])

    from payments.models import AuditLog

    AuditLog.objects.create(
        actor=actor if getattr(actor, "_meta", None) else None,
        telegram_admin_id=telegram_admin_id,
        action="order_status_updated",
        target_type="Order",
        target_id=str(locked_order.id),
        details={"order_number": locked_order.order_number, "from": previous_status, "to": new_status},
    )
    return locked_order


def get_sales_report(period: str = "all") -> dict:
    from payments.models import Payment

    now = timezone.now()
    qs = Order.objects.filter(
        payment__payment_status=Payment.STATUS_VERIFIED,
    ).exclude(order_status=Order.STATUS_CANCELLED)

    if period == "daily":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        qs = qs.filter(created_at__gte=start)
    elif period == "weekly":
        qs = qs.filter(created_at__gte=now - timedelta(days=7))
    elif period == "monthly":
        qs = qs.filter(created_at__gte=now - timedelta(days=30))

    agg = qs.aggregate(confirmed_revenue=Sum("total_amount"))
    confirmed_revenue = agg["confirmed_revenue"] or Decimal("0.00")
    paid_orders_count = qs.count()
    completed_orders_count = qs.filter(order_status=Order.STATUS_COMPLETED).count()

    top_products = list(
        OrderItem.objects.filter(order__in=qs)
        .values("product_id", "product_name_snapshot")
        .annotate(units_sold=Sum("quantity"), revenue=Sum("unit_price"))
        .order_by("-units_sold")[:5]
    )

    return {
        "period": period,
        "confirmed_revenue": str(confirmed_revenue),
        "verified_orders_count": paid_orders_count,
        "completed_orders_count": completed_orders_count,
        "pending_orders_count": Order.objects.filter(
            order_status__in=[Order.STATUS_PENDING_PAYMENT, Order.STATUS_PAYMENT_SUBMITTED]
        ).count(),
        "best_selling_products": [
            {
                "product_id": row["product_id"],
                "name": row["product_name_snapshot"],
                "units_sold": row["units_sold"],
                "revenue": str(row["revenue"] or Decimal("0.00")),
            }
            for row in top_products
        ],
    }
