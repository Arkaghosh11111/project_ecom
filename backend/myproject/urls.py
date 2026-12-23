from django.contrib import admin
from django.conf import settings
from django.urls import include, path, re_path
from django.views.static import serve
from pathlib import Path
from shop.views import home


def serve_product_media(request, path):
    response = serve(request, path, document_root=settings.MEDIA_ROOT)
    if Path(path).suffix.lower() == ".webp":
        response["Content-Type"] = "image/webp"
    return response


urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("shop.urls")),  # ✅ All routes handled here
]

urlpatterns += [
    re_path(
        r"^media/(?P<path>.*)$",
        serve_product_media,
    ),
]
