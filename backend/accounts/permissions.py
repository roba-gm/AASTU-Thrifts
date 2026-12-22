from rest_framework.permissions import BasePermission
from .authentication import TelegramServiceUser


class IsAdminUserOrTelegramBot(BasePermission):
    """Allows access only to store administrators (JWT) or allowlisted Telegram bot admins."""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if isinstance(user, TelegramServiceUser):
            return True
        return bool(getattr(user, "is_store_admin", False))


class IsStoreAdmin(BasePermission):
    """Allows access only to authenticated human store administrators."""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or isinstance(user, TelegramServiceUser):
            return False
        return bool(getattr(user, "is_store_admin", False))
