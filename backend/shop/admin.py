from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from .models import CustomUser, Order, OrderItem, Product, WishlistItem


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


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "price", "stock", "created_at")
    search_fields = ("name", "description")
    fields = ("name", "description", "price", "stock", "image_url", "image", "sizes")


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = ("account_username", "product_name", "price", "created_at")
    search_fields = ("custom_user__username", "django_user__username", "product_name")
    list_filter = ("created_at",)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    readonly_fields = ("size",)
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "account_username",
        "status",
        "payment_method",
        "total",
        "created_at",
    )
    search_fields = ("custom_user__username", "django_user__username", "items__product_name")
    list_filter = ("status", "payment_method", "created_at")
    inlines = (OrderItemInline,)

