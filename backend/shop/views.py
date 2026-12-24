import logging
from decimal import Decimal

import razorpay
import requests
from django.conf import settings
from django.db import IntegrityError, transaction
from django.contrib.auth import authenticate
from django.contrib.auth.hashers import make_password, check_password
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.decorators import api_view

from .demo_products import DEMO_PRODUCTS, DEMO_PRODUCTS_BY_ID
from .models import CustomUser, Order, OrderItem, Product, WishlistItem
from .serializers import (
    ProductSerializer,
    RegisterSerializer,
    ShippingAddressSerializer,
    WishlistItemSerializer,
)


logger = logging.getLogger(__name__)


def _account_owner(user):
    if isinstance(user, CustomUser):
        return {"custom_user": user}
    return {"django_user": user}


def _create_order(
    request,
    product_ids,
    product_sizes,
    shipping_address,
    payment_method,
    order_status,
):
    if not isinstance(product_ids, list) or not product_ids:
        raise ValueError("Select at least one product to order.")

    if len(set(map(str, product_ids))) != len(product_ids):
        raise ValueError("A product can only be included once per order.")
    if not isinstance(product_sizes, dict):
        raise ValueError("Product sizes must be provided as a mapping.")

    products = [
        _product_snapshot(
            product_id,
            require_stock=True,
            selected_size=product_sizes.get(str(product_id), ""),
        )
        for product_id in product_ids
    ]
    total = sum((product["price"] for product in products), Decimal("0.00"))
    with transaction.atomic():
        order = Order.objects.create(
            **_account_owner(request.user),
            **shipping_address,
            payment_method=payment_method,
            status=order_status,
            total=total,
        )
        OrderItem.objects.bulk_create([
            OrderItem(
                order=order,
                product=product["product"],
                product_id_snapshot=product["product_id_snapshot"],
                product_name=product["product_name"],
                price=product["price"],
                size=product["size"],
            )
            for product in products
        ])

    return order


def _validated_shipping_address(data):
    serializer = ShippingAddressSerializer(data=data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def _product_snapshot(product_id, require_stock=False, selected_size=""):
    try:
        product_id = int(product_id)
    except (TypeError, ValueError):
        raise ValueError("A valid product ID is required.")

    if product_id < 0:
        product_data = DEMO_PRODUCTS_BY_ID.get(product_id)
        if product_data is None:
            raise ValueError("The selected demo product does not exist.")
        if require_stock and product_data["stock"] <= 0:
            raise ValueError(f"{product_data['name']} is out of stock.")
        size = _validated_size(selected_size, product_data["sizes"])
        size_prices = product_data.get("size_prices", {})
        size_stocks = product_data.get("size_stocks", {})
        price = (
            Decimal(str(size_prices.get(size)))
            if isinstance(size_prices, dict) and size and size_prices.get(size) not in (None, "")
            else Decimal(product_data["price"])
        )
        return {
            "product": None,
            "product_id_snapshot": product_id,
            "product_name": product_data["name"],
            "description": product_data["description"],
            "price": price,
            "stock": size_stocks.get(size, product_data["stock"]),
            "size": size,
        }

    try:
        product = Product.objects.get(pk=product_id)
    except Product.DoesNotExist:
        raise ValueError("The selected product does not exist.")

    size = _validated_size(selected_size, product.available_sizes)
    size_stock = product.stock_for_size(size)
    if require_stock and size_stock <= 0:
        raise ValueError(f"{product.name} in size {size} is out of stock.")
    return {
        "product": product,
        "product_id_snapshot": product.pk,
        "product_name": product.name,
        "description": product.description,
        "price": product.price_for_size(size),
        "stock": size_stock,
        "size": size,
    }


def _validated_size(selected_size, available_sizes):
    if not isinstance(selected_size, str):
        raise ValueError("A valid product size is required.")
    selected_size = selected_size.strip()
    if selected_size and selected_size not in available_sizes:
        raise ValueError("The selected size is not available for this product.")
    return selected_size


@api_view(["GET"])
def home(request):
    return Response({"message": "Welcome to Home"})


@api_view(["GET"])
def products(request):
    items = Product.objects.all().order_by("-created_at")
    serializer = ProductSerializer(items, many=True, context={"request": request})
    demo_items = [
        {
            **product,
            "category_id": None,
            "category_name": product.get("category", "Streetwear"),
        }
        for product in DEMO_PRODUCTS
    ]
    return Response(list(serializer.data) + demo_items)


class WishlistView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        items = WishlistItem.objects.filter(**_account_owner(request.user))
        serializer = WishlistItemSerializer(items, many=True)
        return Response(serializer.data)

    def post(self, request):
        try:
            product = _product_snapshot(request.data.get("product_id"))
        except ValueError as error:
            return Response({"error": str(error)}, status=status.HTTP_400_BAD_REQUEST)

        item, created = WishlistItem.objects.get_or_create(
            **_account_owner(request.user),
            product_id_snapshot=product["product_id_snapshot"],
            defaults={key: value for key, value in product.items() if key != "size"},
        )
        return Response(
            WishlistItemSerializer(item).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class WishlistItemView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, product_id):
        try:
            product_id = int(product_id)
        except ValueError:
            return Response(
                {"error": "A valid product ID is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        deleted_count, _ = WishlistItem.objects.filter(
            **_account_owner(request.user),
            product_id_snapshot=product_id,
        ).delete()
        if not deleted_count:
            return Response(
                {"error": "Wishlist item not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class OrderView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        shipping_address = _validated_shipping_address(
            request.data.get("shipping_address"),
        )
        try:
            order = _create_order(
                request,
                request.data.get("product_ids"),
                request.data.get("product_sizes", {}),
                shipping_address,
                Order.PAYMENT_CASH_ON_DELIVERY,
                Order.STATUS_PLACED,
            )
        except ValueError as error:
            return Response({"error": str(error)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "id": order.pk,
                "total": str(order.total),
                "payment_method": order.payment_method,
                "status": order.status,
            },
            status=status.HTTP_201_CREATED,
        )


class RazorpayOrderView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
            return Response(
                {"error": "Razorpay payments are not configured."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        shipping_address = _validated_shipping_address(
            request.data.get("shipping_address"),
        )
        try:
            order = _create_order(
                request,
                request.data.get("product_ids"),
                request.data.get("product_sizes", {}),
                shipping_address,
                Order.PAYMENT_RAZORPAY,
                Order.STATUS_PAYMENT_PENDING,
            )
        except ValueError as error:
            return Response({"error": str(error)}, status=status.HTTP_400_BAD_REQUEST)

        client = razorpay.Client(
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
        )
        try:
            gateway_order = client.order.create({
                "amount": int(order.total * 100),
                "currency": "INR",
                "receipt": str(order.pk),
            })
        except (
            razorpay.errors.BadRequestError,
            razorpay.errors.GatewayError,
            razorpay.errors.ServerError,
            requests.exceptions.RequestException,
        ):
            logger.exception("Razorpay order creation failed for order %s", order.pk)
            order.delete()
            return Response(
                {"error": "Unable to start Razorpay checkout. Please try again."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        gateway_order_id = gateway_order.get("id") if isinstance(gateway_order, dict) else None
        if not isinstance(gateway_order_id, str) or not gateway_order_id:
            logger.error("Razorpay returned an invalid order for order %s", order.pk)
            order.delete()
            return Response(
                {"error": "Unable to start Razorpay checkout. Please try again."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        order.razorpay_order_id = gateway_order_id
        order.save(update_fields=["razorpay_order_id"])
        return Response(
            {
                "id": order.pk,
                "total": str(order.total),
                "amount": int(order.total * 100),
                "currency": "INR",
                "key_id": settings.RAZORPAY_KEY_ID,
                "razorpay_order_id": gateway_order_id,
            },
            status=status.HTTP_201_CREATED,
        )


class RazorpayPaymentVerificationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
            return Response(
                {"error": "Razorpay payments are not configured."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        order_id = request.data.get("order_id")
        razorpay_order_id = request.data.get("razorpay_order_id")
        razorpay_payment_id = request.data.get("razorpay_payment_id")
        razorpay_signature = request.data.get("razorpay_signature")
        if (
            isinstance(order_id, bool)
            or not isinstance(order_id, (int, str))
            or not str(order_id).isdigit()
            or not all(
                isinstance(value, str) and value
                for value in (
                    razorpay_order_id,
                    razorpay_payment_id,
                    razorpay_signature,
                )
            )
        ):
            return Response(
                {"error": "Payment verification details are invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            with transaction.atomic():
                order = Order.objects.select_for_update().get(
                    pk=int(order_id),
                    **_account_owner(request.user),
                    payment_method=Order.PAYMENT_RAZORPAY,
                    razorpay_order_id=razorpay_order_id,
                )
                if order.status == Order.STATUS_PAYMENT_PENDING:
                    client = razorpay.Client(
                        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
                    )
                    client.utility.verify_payment_signature({
                        "razorpay_order_id": razorpay_order_id,
                        "razorpay_payment_id": razorpay_payment_id,
                        "razorpay_signature": razorpay_signature,
                    })
                    order.status = Order.STATUS_PLACED
                    order.razorpay_payment_id = razorpay_payment_id
                    order.save(update_fields=["status", "razorpay_payment_id"])
                elif (
                    order.status != Order.STATUS_PLACED
                    or order.razorpay_payment_id != razorpay_payment_id
                ):
                    return Response(
                        {"error": "Pending payment order not found."},
                        status=status.HTTP_404_NOT_FOUND,
                    )
        except Order.DoesNotExist:
            return Response(
                {"error": "Pending payment order not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        except razorpay.errors.SignatureVerificationError:
            return Response(
                {"error": "Razorpay payment signature is invalid."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "id": order.pk,
                "total": str(order.total),
                "payment_method": order.payment_method,
                "status": order.status,
            },
            status=status.HTTP_200_OK,
        )


class RegisterView(APIView):
    def post(self, request):
        try:
            serializer = RegisterSerializer(data=request.data)
            if serializer.is_valid():
                username = serializer.validated_data["username"]
                first_name = serializer.validated_data["first_name"]
                last_name = serializer.validated_data["last_name"]
                email = serializer.validated_data["email"]
                password = serializer.validated_data["password"]

                # Check for duplicates
                if CustomUser.objects.filter(username=username).exists():
                    return Response({"error": "Username already exists"}, status=400)
                if CustomUser.objects.filter(email=email).exists():
                    return Response({"error": "Email already exists"}, status=400)

                # Create user
                user = CustomUser(
                    username=username,
                    first_name=first_name,
                    last_name=last_name,
                    email=email,
                    password=make_password(password),
                    is_verified=True
                )
                user.save()

                return Response({"message": "User registered successfully"}, status=201)

            return Response(serializer.errors, status=400)
        
        except IntegrityError as e:
            return Response({"error": "Database error - user may already exist"}, status=400)
        except Exception as e:
            return Response({"error": f"Registration error: {str(e)}"}, status=500)


class LoginView(APIView):
    def post(self, request):
        try:
            username = request.data.get("username")
            password = request.data.get("password")

            if not username or not password:
                return Response({"error": "Username and password required"}, status=400)

            admin_user = authenticate(username=username, password=password)
            if admin_user is not None:
                refresh = RefreshToken.for_user(admin_user)
                refresh["account_type"] = "django"
                return Response({
                    "refresh": str(refresh),
                    "access": str(refresh.access_token),
                    "first_name": admin_user.first_name,
                    "last_name": admin_user.last_name,
                })

            user = CustomUser.objects.get(username=username)

            if not user.is_verified:
                return Response({"error": "User not verified."}, status=401)

            if check_password(password, user.password):
                refresh = RefreshToken.for_user(user)
                refresh["account_type"] = "custom"
                return Response({
                    "refresh": str(refresh),
                    "access": str(refresh.access_token),
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                })
            return Response({"error": "Invalid username or password."}, status=401)

        except CustomUser.DoesNotExist:
                return Response({"error": "Invalid username or password."}, status=401)
        except Exception as e:
            return Response({"error": f"Login error: {str(e)}"}, status=500)