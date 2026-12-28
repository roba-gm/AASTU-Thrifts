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
            "brand",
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
    name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    condition_display = serializers.CharField(source="get_condition_display", read_only=True)
    availability_display = serializers.CharField(source="get_availability_status_display", read_only=True)

    class Meta:
        model = Product
        fields = (
            "id",
            "name",
            "slug",
            "brand",
            "description",
            "category",
            "category_id",
            "category_name",
            "price",
            "size",
            "color",
            "condition",
            "condition_display",
            "measurements",
            "stock_quantity",
            "availability_status",
            "availability_display",
            "is_featured",
        )
        read_only_fields = ("id", "slug", "category", "condition_display", "availability_display")

    def validate(self, attrs):
        category_name = attrs.pop("category_name", None)
        if not attrs.get("category") and category_name:
            clean_name = category_name.strip()
            cat = Category.objects.filter(name__iexact=clean_name).first()
            if not cat:
                cat, _ = Category.objects.get_or_create(name=clean_name)
            attrs["category"] = cat
        if not self.instance and not attrs.get("category"):
            raise serializers.ValidationError({"category_id": "A category is required."})

        # Derive name automatically if omitted (e.g. Shoes using brand or Others using description)
        if not self.instance and not (attrs.get("name") or "").strip():
            brand = (attrs.get("brand") or "").strip()
            desc = (attrs.get("description") or "").strip()
            color = (attrs.get("color") or "").strip()
            cat_obj = attrs.get("category")
            if brand:
                attrs["name"] = brand[:200]
            elif desc:
                first_line = desc.splitlines()[0].strip()
                attrs["name"] = (first_line[:57] + "...") if len(first_line) > 60 else first_line
            elif color and cat_obj:
                attrs["name"] = f"{color} {cat_obj.name}"[:200]
            else:
                raise serializers.ValidationError({"name": "A product name or description is required."})
        elif "name" in attrs and not (attrs.get("name") or "").strip() and self.instance:
            attrs.pop("name")

        return attrs
