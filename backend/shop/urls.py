from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    home,
    products,
    RegisterView,
    LoginView,
    OrderView,
    RazorpayOrderView,
    RazorpayPaymentVerificationView,
    WishlistItemView,
    WishlistView,
)


urlpatterns = [
    path('', home, name="home"),
    path('products/', products, name='products'),
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('wishlist/', WishlistView.as_view(), name='wishlist'),
    path('wishlist/<str:product_id>/', WishlistItemView.as_view(), name='wishlist-item'),
    path('orders/', OrderView.as_view(), name='orders'),
    path('payments/razorpay/orders/', RazorpayOrderView.as_view(), name='razorpay-order'),
    path(
        'payments/razorpay/verify/',
        RazorpayPaymentVerificationView.as_view(),
        name='razorpay-payment-verify',
    ),
    path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
]
