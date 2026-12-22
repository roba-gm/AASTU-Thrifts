from rest_framework import serializers
from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    line_total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    product_slug = serializers.CharField(source="product.slug", read_only=True)

    class Meta:
        model = OrderItem
        fields = (
            "id",
            "product",
            "product_slug",
            "product_name_snapshot",
            "unit_price",
            "quantity",
            "line_total",
        )


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    order_status_display = serializers.CharField(source="get_order_status_display", read_only=True)
    payment_method_display = serializers.CharField(source="get_payment_method_display", read_only=True)
    fulfillment_method_display = serializers.CharField(source="get_fulfillment_method_display", read_only=True)
    payment_info = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = (
            "id",
            "order_number",
            "customer",
            "customer_name",
            "customer_phone",
            "campus_location",
            "fulfillment_method",
            "fulfillment_method_display",
            "payment_method",
            "payment_method_display",
            "additional_notes",
            "subtotal",
            "total_amount",
            "order_status",
            "order_status_display",
            "reserved_until",
            "items",
            "payment_info",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_payment_info(self, obj):
        payment = getattr(obj, "payment", None)
        if not payment:
            return None
        return {
            "id": payment.id,
            "payment_status": payment.payment_status,
            "payment_status_display": payment.get_payment_status_display(),
            "payment_method": payment.payment_method,
            "amount": str(payment.amount),
            "transaction_reference": payment.transaction_reference,
            "rejection_reason": payment.rejection_reason,
            "verified_at": payment.verified_at,
            "created_at": payment.created_at,
        }


class OrderCreateSerializer(serializers.Serializer):
    customer_name = serializers.CharField(max_length=150)
    customer_phone = serializers.CharField(max_length=30)
    campus_location = serializers.CharField(max_length=255)
    fulfillment_method = serializers.ChoiceField(choices=Order.FULFILLMENT_CHOICES)
    payment_method = serializers.ChoiceField(choices=Order.PAYMENT_METHOD_CHOICES)
    additional_notes = serializers.CharField(required=False, allow_blank=True, default="")


class OrderStatusUpdateSerializer(serializers.Serializer):
    order_status = serializers.ChoiceField(choices=Order.ORDER_STATUS_CHOICES)
