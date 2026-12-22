from rest_framework.exceptions import ValidationError
from orders.services import release_expired_reservations
from products.models import Product
from .models import Cart, CartItem


def get_or_create_cart(user) -> Cart:
    release_expired_reservations()
    cart, _ = Cart.objects.get_or_create(customer=user)
    return cart


def add_item_to_cart(user, product_id: int, quantity: int = 1) -> CartItem:
    if quantity < 1:
        raise ValidationError({"quantity": "Quantity must be at least 1."})

    cart = get_or_create_cart(user)
    try:
        product = Product.objects.get(pk=product_id)
    except Product.DoesNotExist:
        raise ValidationError({"product_id": "Product not found."})

    if not product.is_purchasable:
        raise ValidationError({"product_id": f"{product.name} is currently {product.get_availability_status_display().lower()} and cannot be added to cart."})

    existing = CartItem.objects.filter(cart=cart, product=product).first()
    new_qty = (existing.quantity + quantity) if existing else quantity
    if new_qty > product.stock_quantity:
        raise ValidationError(
            {"quantity": f"Only {product.stock_quantity} unit(s) of {product.name} available."}
        )

    if existing:
        existing.quantity = new_qty
        existing.save(update_fields=["quantity"])
        cart.save(update_fields=["updated_at"])
        return existing

    item = CartItem.objects.create(cart=cart, product=product, quantity=new_qty)
    cart.save(update_fields=["updated_at"])
    return item


def update_cart_item_quantity(user, item_id: int, quantity: int) -> CartItem | None:
    cart = get_or_create_cart(user)
    try:
        item = CartItem.objects.select_related("product").get(pk=item_id, cart=cart)
    except CartItem.DoesNotExist:
        raise ValidationError({"detail": "Cart item not found."})

    if quantity <= 0:
        item.delete()
        cart.save(update_fields=["updated_at"])
        return None

    if not item.product.is_purchasable:
        raise ValidationError({"detail": f"{item.product.name} is no longer available."})

    if quantity > item.product.stock_quantity:
        raise ValidationError({"quantity": f"Only {item.product.stock_quantity} unit(s) available."})

    item.quantity = quantity
    item.save(update_fields=["quantity"])
    cart.save(update_fields=["updated_at"])
    return item
