from django.core.exceptions import ObjectDoesNotExist
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.settings import api_settings

from .models import CustomUser


class AccountJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        if validated_token.get("account_type") != "custom":
            return super().get_user(validated_token)

        try:
            user_id = validated_token[api_settings.USER_ID_CLAIM]
            return CustomUser.objects.get(pk=user_id, is_verified=True)
        except (KeyError, ObjectDoesNotExist):
            raise AuthenticationFailed("User not found or inactive.", code="user_not_found")
