import io
import os
import tempfile
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command, CommandError
from django.test import override_settings
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.test import APITestCase
from PIL import Image

import razorpay

from .models import Category, CustomUser, Order, OrderItem, Product, WishlistItem


class RenderSuperuserBootstrapTests(APITestCase):
    def test_creates_configured_superuser(self):
        environment = {
            "DJANGO_SUPERUSER_USERNAME": "render-admin",
            "DJANGO_SUPERUSER_EMAIL": "render-admin@example.com",
            "DJANGO_SUPERUSER_PASSWORD": "render-admin-password",
        }

        with patch.dict(os.environ, environment):
            call_command("bootstrap_superuser")

        user = get_user_model().objects.get(username="render-admin")
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.check_password("render-admin-password"))

    def test_skips_when_superuser_environment_is_unset(self):
        environment = {
            "DJANGO_SUPERUSER_USERNAME": "",
            "DJANGO_SUPERUSER_EMAIL": "",
            "DJANGO_SUPERUSER_PASSWORD": "",
        }

        with patch.dict(os.environ, environment):
            call_command("bootstrap_superuser")

        self.assertFalse(get_user_model().objects.filter(username="render-admin").exists())

    def test_rejects_partial_superuser_environment(self):
        environment = {
            "DJANGO_SUPERUSER_USERNAME": "render-admin",
            "DJANGO_SUPERUSER_EMAIL": "",
            "DJANGO_SUPERUSER_PASSWORD": "",
        }

        with patch.dict(os.environ, environment):
            with self.assertRaises(CommandError):
                call_command("bootstrap_superuser")

    def test_leaves_existing_superuser_password_unchanged(self):
        user_model = get_user_model()
        user_model.objects.create_superuser(
            username="render-admin",
            email="render-admin@example.com",
            password="existing-password",
        )
        environment = {
            "DJANGO_SUPERUSER_USERNAME": "render-admin",
            "DJANGO_SUPERUSER_EMAIL": "render-admin@example.com",
            "DJANGO_SUPERUSER_PASSWORD": "replacement-password",
        }

        with patch.dict(os.environ, environment):
            call_command("bootstrap_superuser")

        user = user_model.objects.get(username="render-admin")
        self.assertTrue(user.check_password("existing-password"))
        self.assertFalse(user.check_password("replacement-password"))


class AdminUserLoginTests(APITestCase):
    def test_django_superuser_can_log_in_through_api(self):
        user_model = get_user_model()
        user_model.objects.create_superuser(
            username="store-admin",
            email="store-admin@example.com",
            password="test-password-123",
            first_name="Store",
            last_name="Admin",
        )

        response = self.client.post(
            "/login/",
            {"username": "store-admin", "password": "test-password-123"},
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["first_name"], "Store")
        self.assertEqual(response.data["last_name"], "Admin")
        self.assertEqual(
            RefreshToken(response.data["refresh"])["account_type"],
            "django",
        )

    def test_django_admin_refresh_token_can_be_used(self):
        user_model = get_user_model()
        user_model.objects.create_user(
            username="refresh-admin",
            password="admin-password-123",
        )
        login_response = self.client.post(
            "/login/",
            {"username": "refresh-admin", "password": "admin-password-123"},
            format="json",
        )

        refresh_response = self.client.post(
            "/token/refresh/",
            {"refresh": login_response.data["refresh"]},
            format="json",
        )

        self.assertEqual(refresh_response.status_code, 200, refresh_response.data)
        self.assertIn("access", refresh_response.data)

    def test_custom_user_can_still_log_in_through_api(self):
        CustomUser.objects.create(
            username="store-customer",
            first_name="Store",
            last_name="Customer",
            email="store-customer@example.com",
            password=make_password("customer-password-123"),
        )

        response = self.client.post(
            "/login/",
            {"username": "store-customer", "password": "customer-password-123"},
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["first_name"], "Store")
        self.assertEqual(response.data["last_name"], "Customer")
        self.assertEqual(
            RefreshToken(response.data["refresh"])["account_type"],
            "custom",
        )


class PerAccountStoreTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.first_user = user_model.objects.create_user(
            username="first-user",
            password="first-password-123",
        )
        self.second_user = user_model.objects.create_user(
            username="second-user",
            password="second-password-123",
        )
        self.product = Product.objects.create(
            name="Admin Product",
            description="A product created in Django admin.",
            price="42.50",
            stock=3,
        )
        self.shipping_address = {
            "shipping_full_name": "Test Customer",
            "shipping_phone": "9876543210",
            "shipping_address_line1": "10 Test Street",
            "shipping_address_line2": "Apartment 2",
            "shipping_city": "Mumbai",
            "shipping_state": "Maharashtra",
            "shipping_postal_code": "400001",
            "shipping_country": "India",
        }

    def authenticate_as(self, user):
        refresh = RefreshToken.for_user(user)
        refresh["account_type"] = "django"
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}",
        )

    def test_wishlist_is_private_to_each_account(self):
        self.authenticate_as(self.first_user)
        response = self.client.post(
            "/wishlist/",
            {"product_id": self.product.id},
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["name"], "Admin Product")

        self.authenticate_as(self.second_user)
        response = self.client.get("/wishlist/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])
        self.assertEqual(
            WishlistItem.objects.get().django_user_id,
            self.first_user.id,
        )

    def test_custom_user_can_save_a_wishlist_item(self):
        custom_user = CustomUser.objects.create(
            username="custom-customer",
            email="custom-customer@example.com",
            password=make_password("customer-password-123"),
        )
        refresh = RefreshToken.for_user(custom_user)
        refresh["account_type"] = "custom"
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}",
        )

        response = self.client.post(
            "/wishlist/",
            {"product_id": self.product.id},
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(
            WishlistItem.objects.get().custom_user_id,
            custom_user.id,
        )

    def test_custom_user_refresh_keeps_account_authentication(self):
        CustomUser.objects.create(
            username="refresh-customer",
            email="refresh-customer@example.com",
            password=make_password("customer-password-123"),
        )
        login_response = self.client.post(
            "/login/",
            {"username": "refresh-customer", "password": "customer-password-123"},
            format="json",
        )

        refresh_response = self.client.post(
            "/token/refresh/",
            {"refresh": login_response.data["refresh"]},
            format="json",
        )
        self.assertEqual(refresh_response.status_code, 200, refresh_response.data)

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {refresh_response.data['access']}",
        )
        wishlist_response = self.client.get("/wishlist/")

        self.assertEqual(wishlist_response.status_code, 200, wishlist_response.data)

    def test_product_listing_includes_image_url_and_available_sizes(self):
        category = Category.objects.create(name="T-Shirts")
        self.product.category = category
        self.product.size_prices = {"M": "52.75"}
        self.product.size_stocks = {"M": 3}
        self.product.save(update_fields=["category", "size_prices", "size_stocks"])
        response = self.client.get("/products/")

        self.assertEqual(response.status_code, 200)
        product_data = next(item for item in response.data if item["id"] == self.product.id)
        self.assertEqual(product_data["image_url"], "")
        self.assertEqual(product_data["sizes"], ["XS", "S", "M", "L", "XL", "XXL"])
        self.assertEqual(product_data["category_id"], category.id)
        self.assertEqual(product_data["category_name"], "T-Shirts")
        self.assertEqual(product_data["size_prices"]["M"], "52.75")
        self.assertEqual(product_data["size_stocks"]["M"], 3)
        medium_option = next(
            option for option in product_data["size_options"] if option["size"] == "M"
        )
        self.assertEqual(medium_option["price"], "52.75")
        self.assertEqual(medium_option["stock"], 3)

    def test_demo_catalog_has_30_products_with_images_and_sizes(self):
        response = self.client.get("/products/")

        demo_products = [product for product in response.data if product["id"] < 0]
        self.assertEqual(len(demo_products), 30)
        self.assertTrue(all(product["image_url"].startswith("https://") for product in demo_products))
        self.assertTrue(all(product["sizes"] for product in demo_products))

    def test_uploaded_webp_product_image_is_available_when_debug_is_disabled(self):
        image_buffer = io.BytesIO()
        Image.new("RGB", (1, 1), color="red").save(image_buffer, format="WEBP")

        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root, DEBUG=False):
                product = Product.objects.create(
                    name="WebP Product",
                    description="A product with a WebP image.",
                    price="10.00",
                    stock=1,
                    image=SimpleUploadedFile(
                        "product.webp",
                        image_buffer.getvalue(),
                        content_type="image/webp",
                    ),
                )

                response = self.client.get(product.image.url)
                try:
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response["Content-Type"], "image/webp")
                finally:
                    response.close()


    def test_confirmed_order_is_saved_for_the_account(self):
        self.authenticate_as(self.first_user)
        response = self.client.post(
            "/orders/",
            {
                "product_ids": [self.product.id, -1],
                "shipping_address": self.shipping_address,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["total"], "72.49")

        order = Order.objects.get()
        self.assertEqual(order.django_user_id, self.first_user.id)
        self.assertEqual(order.items.count(), 2)
        self.assertEqual(order.shipping_full_name, "Test Customer")
        self.assertEqual(order.shipping_address_line1, "10 Test Street")
        self.assertEqual(order.shipping_city, "Mumbai")
        self.assertEqual(order.shipping_postal_code, "400001")

    def test_order_requires_delivery_address(self):
        self.authenticate_as(self.first_user)
        response = self.client.post(
            "/orders/",
            {"product_ids": [self.product.id]},
            format="json",
        )

        self.assertEqual(response.status_code, 400, response.data)
        self.assertFalse(Order.objects.exists())

    def test_order_saves_selected_product_size(self):
        self.authenticate_as(self.first_user)
        response = self.client.post(
            "/orders/",
            {
                "product_ids": [self.product.id],
                "product_sizes": {str(self.product.id): "M"},
                "shipping_address": self.shipping_address,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(OrderItem.objects.get().size, "M")

    def test_order_uses_the_selected_size_price(self):
        self.product.size_prices = {"XS": "39.50", "M": "52.75", "XL": "61.00"}
        self.product.save(update_fields=["size_prices"])
        self.authenticate_as(self.first_user)

        response = self.client.post(
            "/orders/",
            {
                "product_ids": [self.product.id],
                "product_sizes": {str(self.product.id): "XL"},
                "shipping_address": self.shipping_address,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["total"], "61.00")
        item = OrderItem.objects.get()
        self.assertEqual(str(item.price), "61.00")

    def test_order_uses_per_size_json_price_and_stock(self):
        self.product.size_prices = {"M": "52.75", "XL": "61.00"}
        self.product.size_stocks = {"M": 3, "XL": 0}
        self.product.save(update_fields=["size_prices", "size_stocks"])
        self.authenticate_as(self.first_user)

        response = self.client.post(
            "/orders/",
            {
                "product_ids": [self.product.id],
                "product_sizes": {str(self.product.id): "M"},
                "shipping_address": self.shipping_address,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["total"], "52.75")

    def test_order_rejects_size_with_zero_stock(self):
        self.product.size_stocks = {"XL": 0}
        self.product.save(update_fields=["size_stocks"])
        self.authenticate_as(self.first_user)

        response = self.client.post(
            "/orders/",
            {
                "product_ids": [self.product.id],
                "product_sizes": {str(self.product.id): "XL"},
                "shipping_address": self.shipping_address,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400, response.data)
        self.assertFalse(Order.objects.exists())

    def test_order_rejects_unavailable_product_size(self):
        self.authenticate_as(self.first_user)
        response = self.client.post(
            "/orders/",
            {
                "product_ids": [self.product.id],
                "product_sizes": {str(self.product.id): "XXXL"},
                "shipping_address": self.shipping_address,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400, response.data)
        self.assertFalse(Order.objects.exists())


class RazorpayPaymentTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.first_user = user_model.objects.create_user(
            username="razorpay-customer",
            password="razorpay-password-123",
        )
        self.product = Product.objects.create(
            name="Razorpay Product",
            description="A product used for Razorpay checkout tests.",
            price="42.50",
            stock=3,
        )
        self.shipping_address = {
            "shipping_full_name": "Test Customer",
            "shipping_phone": "9876543210",
            "shipping_address_line1": "10 Test Street",
            "shipping_city": "Mumbai",
            "shipping_state": "Maharashtra",
            "shipping_postal_code": "400001",
            "shipping_country": "India",
        }

    def authenticate_as(self, user):
        refresh = RefreshToken.for_user(user)
        refresh["account_type"] = "django"
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}",
        )

    @override_settings(RAZORPAY_KEY_ID="rzp_test_key", RAZORPAY_KEY_SECRET="test-secret")
    @patch("shop.views.razorpay.Client")
    def test_creates_razorpay_order_using_server_side_total(self, razorpay_client):
        self.authenticate_as(self.first_user)
        razorpay_client.return_value.order.create.return_value = {"id": "order_gateway_123"}

        response = self.client.post(
            "/payments/razorpay/orders/",
            {
                "product_ids": [self.product.id],
                "shipping_address": self.shipping_address,
                "amount": 1,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["total"], "42.50")
        self.assertEqual(response.data["amount"], 4250)
        razorpay_client.return_value.order.create.assert_called_once_with({
            "amount": 4250,
            "currency": "INR",
            "receipt": str(response.data["id"]),
        })
        order = Order.objects.get(pk=response.data["id"])
        self.assertEqual(order.status, Order.STATUS_PAYMENT_PENDING)
        self.assertEqual(order.razorpay_order_id, "order_gateway_123")
        self.assertEqual(order.shipping_city, "Mumbai")

    @override_settings(RAZORPAY_KEY_ID="rzp_test_key", RAZORPAY_KEY_SECRET="test-secret")
    @patch("shop.views.razorpay.Client")
    def test_verified_payment_confirms_order(self, razorpay_client):
        self.authenticate_as(self.first_user)
        razorpay_client.return_value.order.create.return_value = {"id": "order_gateway_123"}
        create_response = self.client.post(
            "/payments/razorpay/orders/",
            {
                "product_ids": [self.product.id],
                "shipping_address": self.shipping_address,
            },
            format="json",
        )

        response = self.client.post(
            "/payments/razorpay/verify/",
            {
                "order_id": create_response.data["id"],
                "razorpay_order_id": "order_gateway_123",
                "razorpay_payment_id": "pay_gateway_123",
                "razorpay_signature": "verified-signature",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"], Order.STATUS_PLACED)
        order = Order.objects.get(pk=create_response.data["id"])
        self.assertEqual(order.razorpay_payment_id, "pay_gateway_123")
        verification_data = {
            "order_id": create_response.data["id"],
            "razorpay_order_id": "order_gateway_123",
            "razorpay_payment_id": "pay_gateway_123",
            "razorpay_signature": "verified-signature",
        }
        retry_response = self.client.post(
            "/payments/razorpay/verify/",
            verification_data,
            format="json",
        )

        self.assertEqual(retry_response.status_code, 200, retry_response.data)
        razorpay_client.return_value.utility.verify_payment_signature.assert_called_once_with({
            "razorpay_order_id": "order_gateway_123",
            "razorpay_payment_id": "pay_gateway_123",
            "razorpay_signature": "verified-signature",
        })

    @override_settings(RAZORPAY_KEY_ID="rzp_test_key", RAZORPAY_KEY_SECRET="test-secret")
    @patch("shop.views.razorpay.Client")
    def test_invalid_signature_does_not_confirm_order(self, razorpay_client):
        self.authenticate_as(self.first_user)
        razorpay_client.return_value.order.create.return_value = {"id": "order_gateway_123"}
        create_response = self.client.post(
            "/payments/razorpay/orders/",
            {
                "product_ids": [self.product.id],
                "shipping_address": self.shipping_address,
            },
            format="json",
        )
        razorpay_client.return_value.utility.verify_payment_signature.side_effect = (
            razorpay.errors.SignatureVerificationError("Invalid signature")
        )

        response = self.client.post(
            "/payments/razorpay/verify/",
            {
                "order_id": create_response.data["id"],
                "razorpay_order_id": "order_gateway_123",
                "razorpay_payment_id": "pay_gateway_123",
                "razorpay_signature": "invalid-signature",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400, response.data)
        order = Order.objects.get(pk=create_response.data["id"])
        self.assertEqual(order.status, Order.STATUS_PAYMENT_PENDING)
        self.assertIsNone(order.razorpay_payment_id)
