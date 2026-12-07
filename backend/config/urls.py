from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("django-admin/", admin.site.urls),  # developer fallback; JCI staff use the React admin
    path("api/auth/", include("accounts.urls")),
    path("api/admin/", include("config.admin_urls")),
    path("api/", include("website.public_urls")),
]

# Django serves uploads only in development. In production let Nginx serve /media/.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
