from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from products.views import CategoryListView


def health_check(_request):
    return JsonResponse({"status": "ok", "service": "aastu-thrifts-api"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="health-check"),
    path("api/accounts/", include("accounts.urls")),
    path("api/categories/", CategoryListView.as_view(), name="category-list"),
    path("api/products/", include("products.urls")),
    path("api/cart/", include("cart.urls")),
    path("api/orders/", include("orders.urls")),
    path("api/payments/", include("payments.urls")),
    path("api/store-settings/", include("store_settings.urls")),
    path("api/admin/", include("config.admin_urls")),
]

if settings.DEBUG and not getattr(settings, "USE_CLOUDINARY", False):
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
