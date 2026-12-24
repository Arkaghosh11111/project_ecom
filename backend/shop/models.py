from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q


# ✅ User Model
class CustomUser(models.Model):
    username = models.CharField(max_length=150, unique=True)
    first_name = models.CharField(max_length=150, blank=True, default="")
    last_name = models.CharField(max_length=150, blank=True, default="")
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)
    is_verified = models.BooleanField(default=True)

    class Meta:
        db_table = 'users'

    def __str__(self):
        return self.username

    @property
    def is_authenticated(self):
        return True


# ✅ Product Category
class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        db_table = 'categories'
        ordering = ["name"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


# ✅ Product Model (separate class)
class Product(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField()
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )
    price = models.DecimalField(max_digits=10, decimal_places=2)
    size_prices = models.JSONField(
        default=dict,
        blank=True,
        help_text='Per-size prices, for example: {"XS": "499.00", "XL": "599.00"}',
    )
    size_stocks = models.JSONField(
        default=dict,
        blank=True,
        help_text='Per-size stock quantities, for example: {"XS": 5, "XL": 2}',
    )
    stock = models.IntegerField()
    image = models.ImageField(upload_to="products/", blank=True)
    image_url = models.URLField(blank=True)
    sizes = models.CharField(
        max_length=100,
        default="XS, S, M, L, XL, XXL",
        help_text="Comma-separated sizes, for example: XS, S, M, L, XL",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'products'

    def __str__(self):
        return self.name

    @property
    def available_sizes(self):
        return [size.strip() for size in self.sizes.split(",") if size.strip()]

    def price_for_size(self, size):
        if not isinstance(self.size_prices, dict):
            return self.price
        size_price = self.size_prices.get(str(size).strip())
        if size_price in (None, ""):
            return self.price
        try:
            return Decimal(str(size_price))
        except Exception:
            return self.price

    def stock_for_size(self, size):
        if not isinstance(self.size_stocks, dict):
            return self.stock
        size_stock = self.size_stocks.get(str(size).strip())
        if size_stock is None:
            return self.stock
        if isinstance(size_stock, bool):
            raise ValueError(f"Invalid stock quantity for size {size}.")
        try:
            quantity = int(size_stock)
        except (TypeError, ValueError):
            raise ValueError(f"Invalid stock quantity for size {size}.")
        if quantity < 0 or str(quantity) != str(size_stock).strip():
            raise ValueError(f"Invalid stock quantity for size {size}.")
        return quantity


class WishlistItem(models.Model):
    django_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="shop_wishlist_items",
    )
    custom_user = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="wishlist_items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="wishlist_items",
    )
    product_id_snapshot = models.IntegerField()
    product_name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                check=(
                    Q(django_user__isnull=False, custom_user__isnull=True)
                    | Q(django_user__isnull=True, custom_user__isnull=False)
                ),
                name="wishlist_one_account_owner",
            ),
            models.UniqueConstraint(
                fields=["django_user", "product_id_snapshot"],
                condition=Q(django_user__isnull=False),
                name="wishlist_django_user_product_uniq",
            ),
            models.UniqueConstraint(
                fields=["custom_user", "product_id_snapshot"],
                condition=Q(custom_user__isnull=False),
                name="wishlist_custom_user_product_uniq",
            ),
        ]

    def __str__(self):
        return f"{self.product_name} ({self.account_username})"

    @property
    def account_username(self):
        return self.custom_user.username if self.custom_user_id else self.django_user.username


class Order(models.Model):
    PAYMENT_CASH_ON_DELIVERY = "cash_on_delivery"
    PAYMENT_RAZORPAY = "razorpay"
    STATUS_PAYMENT_PENDING = "payment_pending"
    STATUS_PLACED = "placed"

    django_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="shop_orders",
    )
    custom_user = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="orders",
    )
    payment_method = models.CharField(
        max_length=32,
        default=PAYMENT_CASH_ON_DELIVERY,
    )
    status = models.CharField(max_length=16, default=STATUS_PLACED)
    razorpay_order_id = models.CharField(
        max_length=64,
        blank=True,
        null=True,
        unique=True,
    )
    razorpay_payment_id = models.CharField(
        max_length=64,
        blank=True,
        null=True,
        unique=True,
    )
    shipping_full_name = models.CharField(max_length=150, blank=True, default="")
    shipping_phone = models.CharField(max_length=20, blank=True, default="")
    shipping_address_line1 = models.CharField(max_length=255, blank=True, default="")
    shipping_address_line2 = models.CharField(max_length=255, blank=True, default="")
    shipping_city = models.CharField(max_length=100, blank=True, default="")
    shipping_state = models.CharField(max_length=100, blank=True, default="")
    shipping_postal_code = models.CharField(max_length=20, blank=True, default="")
    shipping_country = models.CharField(max_length=100, blank=True, default="India")
    total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                check=(
                    Q(django_user__isnull=False, custom_user__isnull=True)
                    | Q(django_user__isnull=True, custom_user__isnull=False)
                ),
                name="order_one_account_owner",
            ),
        ]

    def __str__(self):
        return f"Order #{self.pk} ({self.account_username})"

    @property
    def account_username(self):
        return self.custom_user.username if self.custom_user_id else self.django_user.username


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )
    product_id_snapshot = models.IntegerField()
    product_name = models.CharField(max_length=255)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    size = models.CharField(max_length=32, blank=True)

    def __str__(self):
        return self.product_name