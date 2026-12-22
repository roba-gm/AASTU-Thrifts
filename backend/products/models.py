from decimal import Decimal
from django.core.validators import MinValueValidator
from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or "category"
            slug = base
            idx = 1
            while Category.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{idx}"
                idx += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    CONDITION_LIKE_NEW = "like_new"
    CONDITION_EXCELLENT = "excellent"
    CONDITION_GOOD = "good"
    CONDITION_VINTAGE_WEAR = "vintage_wear"
    CONDITION_CHOICES = (
        (CONDITION_LIKE_NEW, "Like New"),
        (CONDITION_EXCELLENT, "Excellent"),
        (CONDITION_GOOD, "Good"),
        (CONDITION_VINTAGE_WEAR, "Vintage Wear"),
    )

    STATUS_AVAILABLE = "available"
    STATUS_RESERVED = "reserved"
    STATUS_SOLD = "sold"
    AVAILABILITY_CHOICES = (
        (STATUS_AVAILABLE, "Available"),
        (STATUS_RESERVED, "Reserved"),
        (STATUS_SOLD, "Sold"),
    )

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=230, unique=True, blank=True)
    brand = models.CharField(max_length=120, blank=True, default="")
    description = models.TextField(blank=True, default="")
    category = models.ForeignKey(Category, related_name="products", on_delete=models.PROTECT)
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("1.00"))],
    )
    size = models.CharField(max_length=40, blank=True, default="", db_index=True)
    color = models.CharField(max_length=60, blank=True)
    condition = models.CharField(
        max_length=20,
        choices=CONDITION_CHOICES,
        default=CONDITION_EXCELLENT,
        db_index=True,
    )
    measurements = models.CharField(max_length=200, blank=True)
    stock_quantity = models.PositiveIntegerField(default=1)
    availability_status = models.CharField(
        max_length=20,
        choices=AVAILABILITY_CHOICES,
        default=STATUS_AVAILABLE,
        db_index=True,
    )
    is_featured = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["availability_status", "created_at"]),
            models.Index(fields=["category", "availability_status"]),
            models.Index(fields=["price"]),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or "item"
            slug = base
            idx = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{idx}"
                idx += 1
            self.slug = slug
        if self.stock_quantity == 0 and self.availability_status == self.STATUS_AVAILABLE:
            self.availability_status = self.STATUS_SOLD
        super().save(*args, **kwargs)

    @property
    def is_purchasable(self) -> bool:
        return self.availability_status == self.STATUS_AVAILABLE and self.stock_quantity > 0

    def __str__(self) -> str:
        if self.size:
            return f"{self.name} ({self.size}) - ETB {self.price}"
        return f"{self.name} - ETB {self.price}"


class ProductImage(models.Model):
    product = models.ForeignKey(Product, related_name="images", on_delete=models.CASCADE)
    image = models.ImageField(upload_to="products/%Y/%m/")
    alt_text = models.CharField(max_length=200, blank=True)
    is_primary = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_primary", "sort_order", "id"]

    def save(self, *args, **kwargs):
        if self.is_primary and self.product_id:
            ProductImage.objects.filter(product_id=self.product_id, is_primary=True).exclude(pk=self.pk).update(
                is_primary=False
            )
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"Image for {self.product.name}"
