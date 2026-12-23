from rest_framework import serializers
from .models import Product, WishlistItem

class ProductSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    sizes = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            "id",
            "name",
            "description",
            "price",
            "stock",
            "created_at",
            "image_url",
            "sizes",
        )

    def get_image_url(self, product):
        if product.image:
            request = self.context.get("request")
            image_url = product.image.url
            return request.build_absolute_uri(image_url) if request else image_url
        return product.image_url

    def get_sizes(self, product):
        return product.available_sizes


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
