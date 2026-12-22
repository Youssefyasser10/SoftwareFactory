from django.urls import path
from . import views

app_name = "business_tools"

urlpatterns = [
    # الصفحة الرئيسية
    path("", views.tools_home, name="home"),

    # الأدوات الأساسية
    path("invoice/", views.invoice_generator, name="invoice_generator"),
    path("quotation/", views.quotation_generator, name="quotation_generator"),
    path("inventory/", views.inventory_calculator, name="inventory_calculator"),
    path("profit/", views.profit_calculator, name="profit_calculator"),

    # الأدوات الجديدة
    path("break-even/", views.break_even_calculator, name="break_even_calculator"),
    path("salary/", views.salary_calculator, name="salary_calculator"),
    path("expenses/", views.expenses_manager, name="expenses_manager"),
    path("tax/", views.tax_calculator, name="tax_calculator"),
    path("reports/", views.business_reports, name="business_reports"),
    path("crm/", views.crm, name="crm"),
]