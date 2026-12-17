
from django.contrib.sitemaps import Sitemap


class StaticViewSitemap(Sitemap):
    changefreq = "weekly"
    priority = 1.0

    def items(self):
        return ["home", "configurator"]

    def location(self, item):
        if item == "home":
            return "/"
        return "/configure/"
