from django.db.models import Count, ProtectedError, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, parsers, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from accounts.permissions import IsAdminUserOrTelegramBot
from orders.services import release_expired_reservations
from .filters import ProductFilter
from .models import Category, Product, ProductImage
from .serializers import (
    CategorySerializer,
    ProductDetailSerializer,
    ProductImageSerializer,
    ProductListSerializer,
    ProductWriteSerializer,
)


class CategoryListView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = CategorySerializer
    pagination_class = None

    def get_queryset(self):
        return Category.objects.annotate(
            product_count=Count("products", filter=Q(products__availability_status=Product.STATUS_AVAILABLE))
        ).order_by("name")


class ProductListView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = ProductListSerializer
    filterset_class = ProductFilter
    search_fields = ["name", "brand", "description", "color", "size", "category__name"]
    ordering_fields = ["created_at", "price"]
    ordering = ["-created_at"]

    def get_queryset(self):
        release_expired_reservations()
        return Product.objects.select_related("category").prefetch_related("images").all()


class ProductDetailView(generics.RetrieveAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = ProductDetailSerializer

    def get_object(self):
        release_expired_reservations()
        lookup = str(self.kwargs["pk"])
        qs = Product.objects.select_related("category").prefetch_related("images")
        if lookup.isdigit():
            return get_object_or_404(qs, pk=int(lookup))
        return get_object_or_404(qs, slug=lookup)


class AdminProductViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminUserOrTelegramBot]
    queryset = Product.objects.select_related("category").prefetch_related("images").all()
    filterset_class = ProductFilter
    search_fields = ["name", "brand", "description", "size", "color"]
    ordering = ["-created_at"]

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return ProductWriteSerializer
        if self.action == "retrieve":
            return ProductDetailSerializer
        return ProductListSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()
        detail = ProductDetailSerializer(instance, context=self.get_serializer_context())
        return Response(detail.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()
        detail = ProductDetailSerializer(instance, context=self.get_serializer_context())
        return Response(detail.data, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {
                    "detail": (
                        "Cannot delete this product because it is linked to existing orders. "
                        "Mark it as Sold instead."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=True,
        methods=["post"],
        url_path="images",
        parser_classes=[parsers.MultiPartParser, parsers.FormParser],
    )
    def upload_image(self, request, pk=None):
        product = self.get_object()
        image_file = request.FILES.get("image")
        if not image_file:
            return Response({"image": ["Image file is required."]}, status=status.HTTP_400_BAD_REQUEST)

        is_primary = str(request.data.get("is_primary", "")).lower() in ("1", "true", "yes")
        if not product.images.exists():
            is_primary = True

        img = ProductImage.objects.create(
            product=product,
            image=image_file,
            alt_text=request.data.get("alt_text", product.name),
            is_primary=is_primary,
        )
        return Response(ProductImageSerializer(img, context={"request": request}).data, status=status.HTTP_201_CREATED)
