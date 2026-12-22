from django.urls import include, path
from rest_framework.routers import DefaultRouter

from orders.views import (
    AdminOrderDetailView,
    AdminOrderListView,
    AdminOrderStatusUpdateView,
    AdminSalesReportView,
)
from payments.views import (
    AdminPaymentListView,
    AdminRejectPaymentView,
    AdminVerifyPaymentView,
)
from products.views import AdminProductViewSet
from store_settings.views import AdminStoreSettingsView

router = DefaultRouter()
router.register("products", AdminProductViewSet, basename="admin-products")

urlpatterns = [
    path("", include(router.urls)),
    path("orders/", AdminOrderListView.as_view(), name="admin-order-list"),
    path("orders/<int:pk>/", AdminOrderDetailView.as_view(), name="admin-order-detail"),
    path("orders/<int:pk>/status/", AdminOrderStatusUpdateView.as_view(), name="admin-order-status"),
    path("payments/", AdminPaymentListView.as_view(), name="admin-payment-list"),
    path("payments/<int:pk>/verify/", AdminVerifyPaymentView.as_view(), name="admin-payment-verify"),
    path("payments/<int:pk>/reject/", AdminRejectPaymentView.as_view(), name="admin-payment-reject"),
    path("sales/", AdminSalesReportView.as_view(), name="admin-sales-report"),
    path("store-settings/", AdminStoreSettingsView.as_view(), name="admin-store-settings"),
]
