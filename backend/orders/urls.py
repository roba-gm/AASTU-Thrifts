from django.urls import path
from .views import CustomerCancelOrderView, MyOrdersListView, OrderCreateView, OrderDetailView

urlpatterns = [
    path("", OrderCreateView.as_view(), name="order-create"),
    path("my-orders/", MyOrdersListView.as_view(), name="my-orders"),
    path("<str:pk>/", OrderDetailView.as_view(), name="order-detail"),
    path("<int:pk>/cancel/", CustomerCancelOrderView.as_view(), name="order-cancel"),
]
