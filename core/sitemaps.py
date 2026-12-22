from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class StaticViewSitemap(Sitemap):
    changefreq = "weekly"
    protocol = "https"

    def items(self):
        return [
            # الصفحات الرئيسية
            "core:home",
            "core:about",
            "core:contact",

            # تصميم البرامج
            "configurator",

            # مركز أدوات الأعمال
            "business_tools:home",
            "business_tools:invoice_generator",
            "business_tools:quotation_generator",
            "business_tools:inventory_calculator",
            "business_tools:profit_calculator",
            "business_tools:break_even_calculator",
            "business_tools:salary_calculator",
            "business_tools:expenses_manager",
            "business_tools:tax_calculator",
            "business_tools:business_reports",
            "business_tools:crm",
        ]

    def location(self, item):
        return reverse(item)