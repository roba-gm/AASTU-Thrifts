import os
import requests


class DjangoAPIClient:
    """HTTP client for authenticated communication between the Telegram bot and Django API."""

    def __init__(self):
        self.base_url = os.getenv("DJANGO_API_BASE_URL", "http://127.0.0.1:8000/api").rstrip("/")
        self.bot_secret = os.getenv("TELEGRAM_BOT_API_SECRET", "").strip()
        self.timeout = 12

    def _headers(self, admin_id: int) -> dict[str, str]:
        return {
            "X-Telegram-Bot-Secret": self.bot_secret,
            "X-Telegram-Admin-Id": str(admin_id),
        }

    def get(self, path: str, admin_id: int, params: dict | None = None):
        resp = requests.get(
            f"{self.base_url}{path}",
            headers=self._headers(admin_id),
            params=params,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()

    def get_bytes(self, path: str, admin_id: int) -> bytes:
        resp = requests.get(
            f"{self.base_url}{path}",
            headers=self._headers(admin_id),
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.content

    def post(self, path: str, admin_id: int, json: dict | None = None):
        resp = requests.post(
            f"{self.base_url}{path}",
            headers=self._headers(admin_id),
            json=json or {},
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()

    def patch(self, path: str, admin_id: int, json: dict | None = None):
        resp = requests.patch(
            f"{self.base_url}{path}",
            headers=self._headers(admin_id),
            json=json or {},
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()

    def upload_product_image(self, product_id: int, admin_id: int, image_bytes: bytes, filename: str = "product.jpg"):
        resp = requests.post(
            f"{self.base_url}/admin/products/{product_id}/images/",
            headers=self._headers(admin_id),
            files={"image": (filename, image_bytes, "image/jpeg")},
            data={"is_primary": "true"},
            timeout=20,
        )
        resp.raise_for_status()
        return resp.json()
