from django.shortcuts import render
from django.utils import timezone
from datetime import timedelta


def tools_home(request):
    return render(request, "business_tools/tools_home.html")


def invoice_generator(request):
    context = {
        "today": timezone.localdate(),
        "invoice_number": timezone.localdate().strftime("INV-%Y%m%d"),
    }

    return render(
        request,
        "business_tools/invoice_generator.html",
        context
    )


def quotation_generator(request):
    today = timezone.localdate()

    context = {
        "today": today,
        "expiry_date": today + timedelta(days=15),
        "quotation_number": today.strftime("QUO-%Y%m%d"),
    }

    return render(
        request,
        "business_tools/quotation_generator.html",
        context
    )


def inventory_calculator(request):
    return render(
        request,
        "business_tools/inventory_calculator.html"
    )


def profit_calculator(request):
    return render(
        request,
        "business_tools/profit_calculator.html"
    )


# =====================================
# 1. حاسبة نقطة التعادل
# =====================================

def break_even_calculator(request):
    return render(
        request,
        "business_tools/break_even_calculator.html"
    )


# =====================================
# 2. حاسبة الرواتب
# =====================================

def salary_calculator(request):
    return render(
        request,
        "business_tools/salary_calculator.html"
    )


# =====================================
# 3. إدارة المصروفات
# =====================================

def expenses_manager(request):
    return render(
        request,
        "business_tools/expenses_manager.html"
    )


# =====================================
# 4. حاسبة الضرائب
# =====================================

def tax_calculator(request):
    return render(
        request,
        "business_tools/tax_calculator.html"
    )


# =====================================
# 5. تقارير الأعمال
# =====================================

def business_reports(request):
    return render(
        request,
        "business_tools/business_reports.html"
    )


# =====================================
# 6. إدارة العملاء CRM
# =====================================

def crm(request):
    return render(
        request,
        "business_tools/crm.html"
    )