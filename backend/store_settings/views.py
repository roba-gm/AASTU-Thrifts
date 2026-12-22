from rest_framework import generics, permissions
from accounts.permissions import IsAdminUserOrTelegramBot
from .models import StoreSettings
from .serializers import PublicPaymentInfoSerializer, StoreSettingsAdminSerializer


class PublicPaymentInfoView(generics.RetrieveAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = PublicPaymentInfoSerializer

    def get_object(self):
        return StoreSettings.get_solo()


class AdminStoreSettingsView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAdminUserOrTelegramBot]
    serializer_class = StoreSettingsAdminSerializer

    def get_object(self):
        return StoreSettings.get_solo()
