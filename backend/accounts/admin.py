from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ("username", "full_name", "phone_number", "role", "is_active", "date_joined")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("username", "full_name", "phone_number", "email")
    ordering = ("-date_joined",)

    fieldsets = UserAdmin.fieldsets + (
        ("AASTU Thrifts Profile", {"fields": ("full_name", "phone_number", "role", "default_campus_location")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("AASTU Thrifts Profile", {"fields": ("full_name", "phone_number", "email", "role", "default_campus_location")}),
    )
