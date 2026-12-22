from rest_framework import serializers
from orders.models import Order
from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    customer_name = serializers.CharField(source="order.customer_name", read_only=True)
    customer_phone = serializers.CharField(source="order.customer_phone", read_only=True)
    payment_status_display = serializers.CharField(source="get_payment_status_display", read_only=True)
    payment_method_display = serializers.CharField(source="get_payment_method_display", read_only=True)
    receipt_url = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = (
            "id",
            "order",
            "order_number",
            "customer_name",
            "customer_phone",
            "payment_method",
            "payment_method_display",
            "amount",
            "transaction_reference",
            "payment_status",
            "payment_status_display",
            "rejection_reason",
            "verified_at",
            "receipt_url",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_receipt_url(self, obj):
        request = self.context.get("request")
        path = f"/api/payments/{obj.id}/receipt/"
        return request.build_absolute_uri(path) if request else path


class PaymentSubmitSerializer(serializers.Serializer):
    order_id = serializers.IntegerField()
    payment_method = serializers.ChoiceField(choices=Order.PAYMENT_METHOD_CHOICES)
    transaction_reference = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    payment_screenshot = serializers.FileField()


class PaymentRejectSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, default="")
