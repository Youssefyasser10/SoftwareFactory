
from django.contrib import admin
from django.urls import path, include
from django.contrib.sitemaps.views import sitemap
from core.sitemaps import StaticViewSitemap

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
]

