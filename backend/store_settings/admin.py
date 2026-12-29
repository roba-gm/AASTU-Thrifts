from django.contrib import admin
from .models import StoreSettings


@admin.register(StoreSettings)
class StoreSettingsAdmin(admin.ModelAdmin):
    list_display = (
        "account_name",
        "telebirr_number",
        "bank_name",
        "account_number",
        "secondary_bank_name",
        "secondary_account_number",
        "store_phone",
        "updated_at",
    )

    def has_add_permission(self, request):
        return not StoreSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
