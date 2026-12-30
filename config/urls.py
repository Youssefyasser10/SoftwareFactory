
from django.contrib import admin
from django.urls import path, include
from django.contrib.sitemaps.views import sitemap
from core.sitemaps import StaticViewSitemap
from django.conf import settings
from django.conf.urls.static import static
from orders.file_views import protected_drive_file
urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("configure/", include("products.urls")),
    path("accounts/", include("accounts.urls")),
    path(
        "sitemap.xml",
        sitemap,
        {"sitemaps": {"static": StaticViewSitemap}},
        name="django.contrib.sitemaps.views.sitemap",
    ),
    path("orders/", include("orders.urls")),
    path(
    "drive-files/<str:file_id>/",
    protected_drive_file,
    name="protected_drive_file",
),
    path("community/", include("community.urls")),
    path("tools/", include("business_tools.urls")),
    path("ai-factory/", include("ai_factory.urls")),
    path("ai-assistant/", include("ai_assistant.urls")),
    path("smartops/", include("smartops.urls")),
]


if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )


