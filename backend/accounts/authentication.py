import hmac
from dataclasses import dataclass
from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed


@dataclass
class TelegramServiceUser:
    telegram_id: int
    username: str = "telegram_bot"
    role: str = "telegram_bot"
    is_authenticated: bool = True
    is_active: bool = True
    is_staff: bool = False
    is_superuser: bool = False

    @property
    def pk(self) -> str:
        return f"tg_{self.telegram_id}"

    @property
    def id(self):
        return None

    @property
    def is_store_admin(self) -> bool:
        return True


class TelegramBotAuthentication(BaseAuthentication):
    """
    Authenticates requests originating from the private Telegram bot process.
    Requires both a valid shared secret (X-Telegram-Bot-Secret) and an allowlisted
    Telegram administrator user ID (X-Telegram-Admin-Id).
    """

    SECRET_HEADER = "HTTP_X_TELEGRAM_BOT_SECRET"
    ADMIN_ID_HEADER = "HTTP_X_TELEGRAM_ADMIN_ID"

    def authenticate(self, request):
        provided_secret = request.META.get(self.SECRET_HEADER)
        if not provided_secret:
            return None

        expected_secret = getattr(settings, "TELEGRAM_BOT_API_SECRET", "")
        if not expected_secret or not hmac.compare_digest(provided_secret, expected_secret):
            raise AuthenticationFailed("Invalid Telegram bot credentials.")

        raw_admin_id = request.META.get(self.ADMIN_ID_HEADER, "").strip()
        if not raw_admin_id or not raw_admin_id.lstrip("-").isdigit():
            raise AuthenticationFailed("Missing or invalid Telegram administrator ID.")

        admin_id = int(raw_admin_id)
        allowed_ids = getattr(settings, "TELEGRAM_ADMIN_IDS", [])
        if admin_id not in allowed_ids:
            raise AuthenticationFailed("Telegram user is not in the administrator allowlist.")

        return (TelegramServiceUser(telegram_id=admin_id), None)
