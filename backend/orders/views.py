from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminUserOrTelegramBot
from .models import Order
from .serializers import OrderCreateSerializer, OrderSerializer, OrderStatusUpdateSerializer
from .services import (
    create_order_from_cart,
    get_sales_report,
    release_expired_reservations,
    update_order_status,
)


class OrderCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = create_order_from_cart(user=request.user, **serializer.validated_data)
        return Response(OrderSerializer(order, context={"request": request}).data, status=status.HTTP_201_CREATED)


class MyOrdersListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = OrderSerializer

    def get_queryset(self):
        release_expired_reservations()
        return (
            Order.objects.filter(customer=self.request.user)
            .prefetch_related("items", "items__product")
            .select_related("payment")
        )


class OrderDetailView(generics.RetrieveAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = OrderSerializer

    def get_object(self):
        release_expired_reservations()
        lookup = str(self.kwargs["pk"])
        qs = Order.objects.prefetch_related("items", "items__product").select_related("payment")
        if lookup.isdigit():
            order = get_object_or_404(qs, pk=int(lookup))
        else:
            order = get_object_or_404(qs, order_number=lookup)

        user = self.request.user
        if order.customer_id != user.id and not getattr(user, "is_store_admin", False):
            raise PermissionDenied("You do not have permission to view this order.")
        return order


class CustomerCancelOrderView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        if order.customer_id != request.user.id and not getattr(request.user, "is_store_admin", False):
            raise PermissionDenied("You cannot cancel another customer's order.")
        if order.order_status not in (Order.STATUS_PENDING_PAYMENT, Order.STATUS_PAYMENT_SUBMITTED):
            return Response(
                {"detail": "Only unpaid or pending-verification orders can be cancelled."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        updated = update_order_status(order, Order.STATUS_CANCELLED, actor=request.user)
        return Response(OrderSerializer(updated, context={"request": request}).data)


class AdminOrderListView(generics.ListAPIView):
    permission_classes = [IsAdminUserOrTelegramBot]
    serializer_class = OrderSerializer
    filterset_fields = ["order_status", "payment_method", "fulfillment_method"]
    search_fields = ["order_number", "customer_name", "customer_phone", "campus_location"]

    def get_queryset(self):
        release_expired_reservations()
        return Order.objects.prefetch_related("items", "items__product").select_related("payment").all()


class AdminOrderDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAdminUserOrTelegramBot]
    serializer_class = OrderSerializer
    queryset = Order.objects.prefetch_related("items", "items__product").select_related("payment").all()


class AdminOrderStatusUpdateView(APIView):
    permission_classes = [IsAdminUserOrTelegramBot]

    def patch(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        serializer = OrderStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        telegram_admin_id = getattr(request.user, "telegram_id", None)
        updated = update_order_status(
            order,
            serializer.validated_data["order_status"],
            actor=request.user,
            telegram_admin_id=telegram_admin_id,
        )
        return Response(OrderSerializer(updated, context={"request": request}).data)


class AdminSalesReportView(APIView):
    permission_classes = [IsAdminUserOrTelegramBot]

    def get(self, request):
        period = request.query_params.get("period", "all").lower()
        if period not in ("daily", "weekly", "monthly", "all"):
            period = "all"
        return Response(get_sales_report(period))
