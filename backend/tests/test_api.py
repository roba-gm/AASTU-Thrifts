from decimal import Decimal
from io import BytesIO
from PIL import Image
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from orders.models import Order
from payments.models import Payment
from products.models import Category, Product
from store_settings.models import StoreSettings

User = get_user_model()


def _make_test_image(name="receipt.png"):
    buf = BytesIO()
    img = Image.new("RGB", (60, 60), color=(20, 38, 56))
    img.save(buf, format="PNG")
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type="image/png")


@override_settings(
    TELEGRAM_NOTIFICATIONS_ENABLED=False,
    TELEGRAM_BOT_API_SECRET="test-bot-secret",
    TELEGRAM_ADMIN_IDS=[999001],
)
class AastuThriftsAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        StoreSettings.get_solo()
        self.category = Category.objects.create(name="Outerwear", description="Vintage jackets")
        self.product = Product.objects.create(
            name="90s Denim Jacket",
            description="Classic indigo jacket",
            category=self.category,
            price=Decimal("1200.00"),
            size="L",
            color="Indigo",
            condition=Product.CONDITION_EXCELLENT,
            stock_quantity=1,
            availability_status=Product.STATUS_AVAILABLE,
        )
        self.admin_user = User.objects.create_user(
            username="admin_owner",
            full_name="Store Owner",
            phone_number="+251911000001",
            password="StrongPassword123!",
            role=User.ROLE_ADMIN,
            is_staff=True,
        )

    def _register_customer(self, phone="+251911223344", name="Abebe Kebede"):
        resp = self.client.post(
            "/api/accounts/register/",
            {
                "full_name": name,
                "phone_number": phone,
                "password": "StrongPassword123!",
                "default_campus_location": "Block 12",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 201)
        return resp.data["access"], resp.data["user"]

    def test_register_login_and_profile(self):
        token, _ = self._register_customer("0911223344")
        login_resp = self.client.post(
            "/api/accounts/login/",
            {"phone_number": "+251911223344", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(login_resp.status_code, 200)
        self.assertIn("access", login_resp.data)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        profile_resp = self.client.get("/api/accounts/profile/")
        self.assertEqual(profile_resp.status_code, 200)
        self.assertEqual(profile_resp.data["phone_number"], "+251911223344")

    def test_order_creation_free_delivery_and_ignore_frontend_totals(self):
        token, _ = self._register_customer()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        add_resp = self.client.post(
            "/api/cart/items/",
            {"product_id": self.product.id, "quantity": 1},
            format="json",
        )
        self.assertEqual(add_resp.status_code, 201)
        self.assertEqual(Decimal(add_resp.data["subtotal"]), Decimal("1200.00"))
        self.assertEqual(Decimal(add_resp.data["total_amount"]), Decimal("1200.00"))

        # Even if client tries to inject total_amount or delivery_fee, backend ignores it
        order_resp = self.client.post(
            "/api/orders/",
            {
                "customer_name": "Abebe Kebede",
                "customer_phone": "0911223344",
                "campus_location": "AASTU Main Gate",
                "fulfillment_method": Order.FULFILLMENT_DELIVERY,
                "payment_method": Order.PAYMENT_TELEBIRR,
                "total_amount": "1.00",
                "delivery_fee": "50.00",
            },
            format="json",
        )
        self.assertEqual(order_resp.status_code, 201)
        self.assertEqual(Decimal(order_resp.data["subtotal"]), Decimal("1200.00"))
        self.assertEqual(Decimal(order_resp.data["total_amount"]), Decimal("1200.00"))
        self.assertNotIn("delivery_fee", order_resp.data)

        # Unique item is now reserved and cannot be purchased by another customer
        self.product.refresh_from_db()
        self.assertEqual(self.product.availability_status, Product.STATUS_RESERVED)
        self.assertEqual(self.product.stock_quantity, 0)

        token2, _ = self._register_customer("+251922334455", "Sara Tesfaye")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token2}")
        second_add = self.client.post(
            "/api/cart/items/",
            {"product_id": self.product.id, "quantity": 1},
            format="json",
        )
        self.assertEqual(second_add.status_code, 400)

    def test_payment_submission_verification_and_authorization(self):
        token, _ = self._register_customer()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.client.post("/api/cart/items/", {"product_id": self.product.id, "quantity": 1}, format="json")
        order_resp = self.client.post(
            "/api/orders/",
            {
                "customer_name": "Abebe Kebede",
                "customer_phone": "0911223344",
                "campus_location": "Student Lounge",
                "fulfillment_method": Order.FULFILLMENT_PICKUP,
                "payment_method": Order.PAYMENT_BANK_TRANSFER,
            },
            format="json",
        )
        order_id = order_resp.data["id"]

        pay_resp = self.client.post(
            "/api/payments/submit/",
            {
                "order_id": order_id,
                "payment_method": Order.PAYMENT_BANK_TRANSFER,
                "transaction_reference": "FT26350ABC",
                "payment_screenshot": _make_test_image(),
            },
            format="multipart",
        )
        self.assertEqual(pay_resp.status_code, 201)
        self.assertEqual(pay_resp.data["payment_status"], Payment.STATUS_VERIFICATION_PENDING)
        payment_id = pay_resp.data["id"]

        # Another customer cannot view the order or payment receipt
        token2, _ = self._register_customer("+251933445566", "Hana Bekele")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token2}")
        self.assertEqual(self.client.get(f"/api/orders/{order_id}/").status_code, 403)
        self.assertEqual(self.client.get(f"/api/payments/{payment_id}/receipt/").status_code, 403)

        # Customer cannot verify own payment
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(self.client.post(f"/api/admin/payments/{payment_id}/verify/").status_code, 403)

        # Unauthorized Telegram ID is rejected
        self.client.credentials(
            HTTP_X_TELEGRAM_BOT_SECRET="test-bot-secret",
            HTTP_X_TELEGRAM_ADMIN_ID="111111",
        )
        self.assertEqual(self.client.post(f"/api/admin/payments/{payment_id}/verify/").status_code, 403)

        # Authorized Telegram admin verifies payment
        self.client.credentials(
            HTTP_X_TELEGRAM_BOT_SECRET="test-bot-secret",
            HTTP_X_TELEGRAM_ADMIN_ID="999001",
        )
        verify_resp = self.client.post(f"/api/admin/payments/{payment_id}/verify/")
        self.assertEqual(verify_resp.status_code, 200)
        self.assertEqual(verify_resp.data["payment_status"], Payment.STATUS_VERIFIED)

        self.product.refresh_from_db()
        self.assertEqual(self.product.availability_status, Product.STATUS_SOLD)

    def test_telegram_admin_create_category_specific_products(self):
        self.client.credentials(
            HTTP_X_TELEGRAM_BOT_SECRET="test-bot-secret",
            HTTP_X_TELEGRAM_ADMIN_ID="999001",
        )

        # Shoes: brand(name), color, size, price
        shoe_resp = self.client.post(
            "/api/admin/products/",
            {
                "category_name": "Shoes",
                "brand": "Nike Air Force 1",
                "color": "White",
                "size": "42",
                "price": "2400.00",
                "description": "",
            },
            format="json",
        )
        self.assertEqual(shoe_resp.status_code, 201)
        shoe_obj = Product.objects.get(pk=shoe_resp.data["id"])
        self.assertEqual(shoe_obj.name, "Nike Air Force 1")
        self.assertEqual(shoe_obj.brand, "Nike Air Force 1")
        self.assertEqual(shoe_obj.size, "42")

        # Others: just description and price
        others_resp = self.client.post(
            "/api/admin/products/",
            {
                "category_name": "Others",
                "description": "Vintage braided leather belt in great shape",
                "price": "380.00",
            },
            format="json",
        )
        self.assertEqual(others_resp.status_code, 201)
        others_obj = Product.objects.get(pk=others_resp.data["id"])
        self.assertEqual(others_obj.name, "Vintage braided leather belt in great shape")
        self.assertEqual(others_obj.size, "")

        # Hoodies: size, color, price, description
        hoodie_resp = self.client.post(
            "/api/admin/products/",
            {
                "category_name": "Hoodies",
                "size": "L",
                "color": "Charcoal",
                "price": "950.00",
                "description": "Heavyweight fleece hoodie",
            },
            format="json",
        )
        self.assertEqual(hoodie_resp.status_code, 201)
        hoodie_obj = Product.objects.get(pk=hoodie_resp.data["id"])
        self.assertEqual(hoodie_obj.name, "Heavyweight fleece hoodie")
        self.assertEqual(hoodie_obj.size, "L")
        self.assertEqual(hoodie_obj.color, "Charcoal")

    def test_telegram_admin_edit_and_delete_product(self):
        # Unauthorized Telegram ID cannot edit or delete
        self.client.credentials(
            HTTP_X_TELEGRAM_BOT_SECRET="test-bot-secret",
            HTTP_X_TELEGRAM_ADMIN_ID="111111",
        )
        self.assertEqual(
            self.client.patch(f"/api/admin/products/{self.product.id}/", {"price": "999.00"}, format="json").status_code,
            403,
        )
        self.assertEqual(self.client.delete(f"/api/admin/products/{self.product.id}/").status_code, 403)

        # Authorized Telegram admin edits product fields
        self.client.credentials(
            HTTP_X_TELEGRAM_BOT_SECRET="test-bot-secret",
            HTTP_X_TELEGRAM_ADMIN_ID="999001",
        )
        patch_resp = self.client.patch(
            f"/api/admin/products/{self.product.id}/",
            {
                "name": "90s Washed Denim Jacket",
                "price": "1350.00",
                "size": "XL",
                "color": "Washed Blue",
                "condition": Product.CONDITION_LIKE_NEW,
                "category_name": "Hoodies",
            },
            format="json",
        )
        self.assertEqual(patch_resp.status_code, 200)
        self.assertEqual(patch_resp.data["availability_display"], "Available")
        self.assertEqual(patch_resp.data["condition_display"], "Like New")

        self.product.refresh_from_db()
        self.assertEqual(self.product.name, "90s Washed Denim Jacket")
        self.assertEqual(self.product.price, Decimal("1350.00"))
        self.assertEqual(self.product.size, "XL")
        self.assertEqual(self.product.category.name, "Hoodies")

        # Deleting a standalone product succeeds
        del_resp = self.client.delete(f"/api/admin/products/{self.product.id}/")
        self.assertEqual(del_resp.status_code, 204)
        self.assertFalse(Product.objects.filter(pk=self.product.id).exists())

    def test_telegram_admin_delete_ordered_product_returns_clean_error(self):
        token, _ = self._register_customer("+251944556677", "Mekdes Alemu")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.client.post("/api/cart/items/", {"product_id": self.product.id, "quantity": 1}, format="json")
        order_resp = self.client.post(
            "/api/orders/",
            {
                "customer_name": "Mekdes Alemu",
                "customer_phone": "+251944556677",
                "campus_location": "Block 5",
                "fulfillment_method": Order.FULFILLMENT_PICKUP,
                "payment_method": Order.PAYMENT_TELEBIRR,
            },
            format="json",
        )
        self.assertEqual(order_resp.status_code, 201)

        self.client.credentials(
            HTTP_X_TELEGRAM_BOT_SECRET="test-bot-secret",
            HTTP_X_TELEGRAM_ADMIN_ID="999001",
        )
        del_resp = self.client.delete(f"/api/admin/products/{self.product.id}/")
        self.assertEqual(del_resp.status_code, 400)
        self.assertIn("existing orders", del_resp.data["detail"])
        self.assertTrue(Product.objects.filter(pk=self.product.id).exists())

    def test_public_payment_info_includes_accounts_and_phone(self):
        resp = self.client.get("/api/store-settings/payment-info/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["account_name"], "Roba Girmaye")
        self.assertEqual(resp.data["telebirr_number"], "0984518604")
        self.assertEqual(resp.data["account_number"], "1000406284623")
        self.assertEqual(resp.data["secondary_bank_name"], "Awash Bank")
        self.assertEqual(resp.data["secondary_account_number"], "013351419348900")
        self.assertEqual(resp.data["store_phone"], "+25966710493")
