from rest_framework import serializers
from .models import Category, Product, ProductImage


class CategorySerializer(serializers.ModelSerializer):
    product_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Category
        fields = ("id", "name", "slug", "description", "product_count")


class ProductImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = ("id", "image", "image_url", "alt_text", "is_primary", "sort_order")

    def get_image_url(self, obj):
        if not obj.image:
            return None
        request = self.context.get("request")
        url = obj.image.url
        return request.build_absolute_uri(url) if request else url


class ProductListSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    primary_image = serializers.SerializerMethodField()
    condition_display = serializers.CharField(source="get_condition_display", read_only=True)
    availability_display = serializers.CharField(source="get_availability_status_display", read_only=True)

    class Meta:
        model = Product
        fields = (
            "id",
            "name",
            "slug",
            "category",
            "price",
            "size",
            "color",
            "condition",
            "condition_display",
            "stock_quantity",
            "availability_status",
            "availability_display",
            "is_featured",
            "is_purchasable",
            "primary_image",
            "created_at",
        )

    def get_primary_image(self, obj):
        images = list(obj.images.all())
        primary = next((img for img in images if img.is_primary), images[0] if images else None)
        if not primary:
            return None
        return ProductImageSerializer(primary, context=self.context).data


class ProductDetailSerializer(ProductListSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    related_products = serializers.SerializerMethodField()

    class Meta(ProductListSerializer.Meta):
        fields = ProductListSerializer.Meta.fields + (
            "description",
            "measurements",
            "images",
            "related_products",
            "updated_at",
        )

    def get_related_products(self, obj):
        qs = (
            Product.objects.filter(category=obj.category, availability_status=Product.STATUS_AVAILABLE)
            .exclude(pk=obj.pk)
            .prefetch_related("images", "category")[:4]
        )
        return ProductListSerializer(qs, many=True, context=self.context).data


class ProductWriteSerializer(serializers.ModelSerializer):
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source="category", write_only=True, required=False
    )
    category_name = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = Product
        fields = (
            "id",
            "name",
            "slug",
            "description",
            "category",
            "category_id",
            "category_name",
            "price",
            "size",
            "color",
            "condition",
            "measurements",
            "stock_quantity",
            "availability_status",
            "is_featured",
        )
        read_only_fields = ("id", "slug", "category")

    def validate(self, attrs):
        category_name = attrs.pop("category_name", None)
        if not attrs.get("category") and category_name:
            cat, _ = Category.objects.get_or_create(name=category_name.strip())
            attrs["category"] = cat
        if not self.instance and not attrs.get("category"):
            raise serializers.ValidationError({"category_id": "A category is required."})
        return attrs
