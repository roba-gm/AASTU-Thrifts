from rest_framework import serializers
from .models import StoreSettings


class PublicPaymentInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = StoreSettings
        fields = (
            "bank_name",
            "account_name",
            "account_number",
            "secondary_bank_name",
            "secondary_account_number",
            "telebirr_number",
            "store_phone",
            "reservation_duration_minutes",
            "pickup_instructions",
        )


class StoreSettingsAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = StoreSettings
        fields = (
            "bank_name",
            "account_name",
            "account_number",
            "secondary_bank_name",
            "secondary_account_number",
            "telebirr_number",
            "store_phone",
            "telegram_chat_id",
            "reservation_duration_minutes",
            "pickup_instructions",
            "updated_at",
        )
        read_only_fields = ("updated_at",)
