from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from .models import Category, CustomUser, Order, OrderItem, Product, ProductSizePrice, WishlistItem


class WishlistItemInline(admin.TabularInline):
    model = WishlistItem
    fields = ("product_name", "price", "stock", "created_at")
    readonly_fields = fields
    extra = 0


class OrderInline(admin.TabularInline):
    model = Order
    fields = ("id", "status", "payment_method", "total", "created_at")
    readonly_fields = fields
    show_change_link = True
    extra = 0


@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):
    list_display = ("username", "first_name", "last_name", "email", "is_verified")
    search_fields = ("username", "first_name", "last_name", "email")
    inlines = (WishlistItemInline, OrderInline)


user_model = get_user_model()
if admin.site.is_registered(user_model):
    admin.site.unregister(user_model)


@admin.register(user_model)
class StoreDjangoUserAdmin(DjangoUserAdmin):
    inlines = (WishlistItemInline, OrderInline)


class ProductSizePriceInline(admin.TabularInline):
    model = ProductSizePrice
    extra = 6
    fields = ("size", "price")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "stock", "created_at")
    search_fields = ("name", "description", "category__name")
    list_filter = ("category",)
    fields = (
        "name",
        "description",
        "category",
        "price",
        "size_prices",
        "stock",
        "image_url",
        "image",
        "sizes",
    )
    inlines = (ProductSizePriceInline,)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = ("account_username", "product_name", "price", "created_at")
    search_fields = ("custom_user__username", "django_user__username", "product_name")
    list_filter = ("created_at",)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    readonly_fields = ("product_name", "size", "price", "quantity")
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "account_username",
        "status",
        "payment_method",
        "total",
        "shipping_full_name",
        "shipping_phone",
        "shipping_city",
        "shipping_postal_code",
        "created_at",
    )
    search_fields = (
        "custom_user__username",
        "django_user__username",
        "items__product_name",
        "shipping_full_name",
        "shipping_phone",
        "shipping_address_line1",
        "shipping_city",
        "shipping_postal_code",
    )
    list_filter = ("status", "payment_method", "created_at")
    readonly_fields = (
        "django_user",
        "custom_user",
        "payment_method",
        "razorpay_order_id",
        "razorpay_payment_id",
        "shipping_full_name",
        "shipping_phone",
        "shipping_address_line1",
        "shipping_address_line2",
        "shipping_city",
        "shipping_state",
        "shipping_postal_code",
        "shipping_country",
        "total",
        "created_at",
    )
    fieldsets = (
        ("Order", {
            "fields": (
                "django_user",
                "custom_user",
                "status",
                "payment_method",
                "total",
                "razorpay_order_id",
                "razorpay_payment_id",
                "created_at",
            )
        }),
        ("Delivery Details", {
            "fields": (
                "shipping_full_name",
                "shipping_phone",
                "shipping_address_line1",
                "shipping_address_line2",
                "shipping_city",
                "shipping_state",
                "shipping_postal_code",
                "shipping_country",
            )
        }),
    )
    inlines = (OrderItemInline,)

