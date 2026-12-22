from django.urls import path
from .views import PaymentDetailView, PaymentReceiptDownloadView, PaymentSubmitView

urlpatterns = [
    path("submit/", PaymentSubmitView.as_view(), name="payment-submit"),
    path("<int:pk>/", PaymentDetailView.as_view(), name="payment-detail"),
    path("<int:pk>/receipt/", PaymentReceiptDownloadView.as_view(), name="payment-receipt"),
]
