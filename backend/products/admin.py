from django.contrib import admin
from .models import Category, Product, ProductImage


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "created_at")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "brand",
        "category",
        "price",
        "size",
        "condition",
        "stock_quantity",
        "availability_status",
        "is_featured",
        "created_at",
    )
    list_filter = ("availability_status", "condition", "category", "is_featured", "size")
    search_fields = ("name", "brand", "description", "color", "size")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductImageInline]
