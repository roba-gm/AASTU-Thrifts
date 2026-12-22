import mimetypes
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from rest_framework import generics, parsers, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminUserOrTelegramBot
from .models import Payment
from .serializers import PaymentRejectSerializer, PaymentSerializer, PaymentSubmitSerializer
from .services import reject_payment, submit_payment_proof, verify_payment


class PaymentSubmitView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser]
    throttle_scope = "payment_submit"

    def post(self, request):
        serializer = PaymentSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment = submit_payment_proof(
            user=request.user,
            order_id=serializer.validated_data["order_id"],
            payment_method=serializer.validated_data["payment_method"],
            payment_screenshot=serializer.validated_data["payment_screenshot"],
            transaction_reference=serializer.validated_data.get("transaction_reference", ""),
        )
        return Response(PaymentSerializer(payment, context={"request": request}).data, status=status.HTTP_201_CREATED)


class PaymentDetailView(generics.RetrieveAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = PaymentSerializer

    def get_object(self):
        payment = get_object_or_404(Payment.objects.select_related("order"), pk=self.kwargs["pk"])
        user = self.request.user
        if payment.order.customer_id != user.id and not getattr(user, "is_store_admin", False):
            raise PermissionDenied("You do not have permission to view this payment.")
        return payment


class PaymentReceiptDownloadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        payment = get_object_or_404(Payment.objects.select_related("order"), pk=pk)
        user = request.user
        if payment.order.customer_id != user.id and not getattr(user, "is_store_admin", False):
            raise PermissionDenied("You do not have permission to access this payment receipt.")
        if not payment.payment_screenshot:
            raise Http404("Receipt not found.")
        try:
            file_handle = payment.payment_screenshot.open("rb")
        except FileNotFoundError:
            raise Http404("Receipt file not found.")
        content_type, _ = mimetypes.guess_type(payment.payment_screenshot.name)
        return FileResponse(file_handle, content_type=content_type or "application/octet-stream")


class AdminPaymentListView(generics.ListAPIView):
    permission_classes = [IsAdminUserOrTelegramBot]
    serializer_class = PaymentSerializer
    filterset_fields = ["payment_status", "payment_method"]
    search_fields = ["order__order_number", "transaction_reference", "order__customer_name"]
    queryset = Payment.objects.select_related("order").all()


class AdminVerifyPaymentView(APIView):
    permission_classes = [IsAdminUserOrTelegramBot]

    def post(self, request, pk):
        telegram_admin_id = getattr(request.user, "telegram_id", None)
        payment = verify_payment(pk, actor=request.user, telegram_admin_id=telegram_admin_id)
        return Response(PaymentSerializer(payment, context={"request": request}).data)


class AdminRejectPaymentView(APIView):
    permission_classes = [IsAdminUserOrTelegramBot]

    def post(self, request, pk):
        serializer = PaymentRejectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        telegram_admin_id = getattr(request.user, "telegram_id", None)
        payment = reject_payment(
            pk,
            reason=serializer.validated_data.get("reason", ""),
            actor=request.user,
            telegram_admin_id=telegram_admin_id,
        )
        return Response(PaymentSerializer(payment, context={"request": request}).data)
