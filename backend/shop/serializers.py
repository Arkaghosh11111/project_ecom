from rest_framework import serializers
from .models import Product, WishlistItem

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = '__all__'


class WishlistItemSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="product_id_snapshot")
    name = serializers.CharField(source="product_name")

    class Meta:
        model = WishlistItem
        fields = ("id", "name", "description", "price", "stock")


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField()
    first_name = serializers.CharField(required=False, allow_blank=True, default="")
    last_name = serializers.CharField(required=False, allow_blank=True, default="")
    email = serializers.EmailField()
    password = serializers.CharField()

class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()
