from django.urls import path
from .views import PublicPaymentInfoView

urlpatterns = [
    path("payment-info/", PublicPaymentInfoView.as_view(), name="store-payment-info"),
]
