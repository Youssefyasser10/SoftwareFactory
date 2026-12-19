
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.contrib import messages
PROGRAM_MODULES = {
    "school": [
        {"id": "school_students", "name": "إدارة الطلاب", "price": 3, "days": 1},
        {"id": "school_grades", "name": "إدارة الدرجات والنتائج", "price": 4, "days": 1},
        {"id": "school_attendance", "name": "إدارة الغياب والحضور", "price": 3, "days": 1},
        {"id": "school_fees", "name": "إدارة المصروفات", "price": 3, "days": 1},
        {"id": "school_schedule", "name": "إدارة الجداول والحصص", "price": 3, "days": 1},
        {"id": "school_teachers", "name": "إدارة المدرسين", "price": 3, "days": 1},
        {"id": "school_exams", "name": "إدارة الامتحانات", "price": 4, "days": 2},
        {"id": "school_classes", "name": "إدارة الفصول", "price": 2, "days": 1},
    ],

    "clinic": [
        {"id": "clinic_patients", "name": "إدارة المرضى", "price": 3, "days": 1},
        {"id": "clinic_appointments", "name": "إدارة الحجوزات", "price": 3, "days": 1},
        {"id": "clinic_doctors", "name": "إدارة الأطباء", "price": 3, "days": 1},
        {"id": "clinic_sessions", "name": "إدارة الجلسات", "price": 3, "days": 1},
        {"id": "clinic_records", "name": "السجلات الطبية", "price": 5, "days": 2},
        {"id": "clinic_invoices", "name": "إدارة الفواتير", "price": 3, "days": 1},
    ],

    "inventory": [
        {"id": "inventory_products", "name": "إدارة المنتجات", "price": 2, "days": 1},
        {"id": "inventory_stock", "name": "إدارة المخزون", "price": 3, "days": 1},
        {"id": "inventory_purchases", "name": "إدارة المشتريات", "price": 3, "days": 1},
        {"id": "inventory_sales", "name": "إدارة المبيعات", "price": 3, "days": 1},
        {"id": "inventory_suppliers", "name": "إدارة الموردين", "price": 2, "days": 1},
    ],

    "company": [
        {"id": "company_employees", "name": "إدارة الموظفين", "price": 3, "days": 1},
        {"id": "company_tasks", "name": "إدارة المهام", "price": 3, "days": 1},
        {"id": "company_clients", "name": "إدارة العملاء", "price": 3, "days": 1},
        {"id": "company_projects", "name": "إدارة المشاريع", "price": 4, "days": 2},
        {"id": "company_departments", "name": "إدارة الأقسام", "price": 2, "days": 1},
    ],

    "finance": [
        {"id": "finance_accounts", "name": "إدارة الحسابات", "price": 3, "days": 1},
        {"id": "finance_income", "name": "إدارة الإيرادات", "price": 2, "days": 1},
        {"id": "finance_expenses", "name": "إدارة المصروفات", "price": 2, "days": 1},
        {"id": "finance_transactions", "name": "إدارة المعاملات المالية", "price": 4, "days": 2},
        {"id": "finance_reports", "name": "التقارير المالية", "price": 3, "days": 1},
    ],

    "training": [
        {"id": "training_students", "name": "إدارة المتدربين", "price": 2, "days": 1},
        {"id": "training_courses", "name": "إدارة الدورات", "price": 3, "days": 1},
        {"id": "training_instructors", "name": "إدارة المدربين", "price": 2, "days": 1},
        {"id": "training_attendance", "name": "الحضور والغياب", "price": 2, "days": 1},
        {"id": "training_certificates", "name": "إصدار الشهادات", "price": 3, "days": 1},
    ],
}
def configurator(request):

    programs = [
        {
            "id": "school",
            "name": "إدارة المدارس",
            "description": "إدارة الطلاب والحضور والدرجات والمصروفات والجداول.",
            "price": 3,
            "days": 1,
            "icon": "🎓",
        },
        {
            "id": "clinic",
            "name": "إدارة العيادات",
            "description": "إدارة المرضى والحجوزات والجلسات والفواتير.",
            "price": 5,
            "days": 2,
            "icon": "🏥",
        },
        {
            "id": "inventory",
            "name": "إدارة المخازن",
            "description": "إدارة المنتجات والمخزون والمشتريات والمبيعات.",
            "price": 3,
            "days": 1,
            "icon": "📦",
        },
        {
            "id": "company",
            "name": "إدارة الشركات",
            "description": "إدارة الموظفين والمهام والعملاء والتقارير.",
            "price": 7,
            "days": 2,
            "icon": "🏢",
        },
        {
            "id": "finance",
            "name": "الإدارة المالية",
            "description": "إدارة الحسابات والإيرادات والمصروفات والتقارير.",
            "price": 4,
            "days": 1,
            "icon": "💰",
        },
        {
            "id": "training",
            "name": "إدارة مراكز التدريب",
            "description": "إدارة المتدربين والدورات والمدربين والشهادات.",
            "price": 5,
            "days": 2,
            "icon": "📚",
        },
    ]

    features = [
        {"id": "reports", "name": "تقارير وإحصائيات متقدمة", "price": 3, "days": 1},
        {"id": "notifications", "name": "نظام الإشعارات والتنبيهات", "price": 2, "days": 1},
        {"id": "users", "name": "إدارة المستخدمين والصلاحيات", "price": 3, "days": 1},
        {"id": "backup", "name": "النسخ الاحتياطي واستعادة البيانات", "price": 2, "days": 1},
        {"id": "ai", "name": "مساعد ذكاء اصطناعي", "price": 10, "days": 3},
        {"id": "payments", "name": "إدارة المدفوعات والفواتير", "price": 5, "days": 2},
    ]

    return render(request, "products/configurator.html", {
    "programs": programs,
    "features": features,
    "modules_by_program": PROGRAM_MODULES,
})


def review_order(request):

    if request.method != "POST":
        return redirect("configurator")

    program_id = request.POST.get("program")
    build_type = request.POST.get("build_type")
    platform = request.POST.get("platform")
    language = request.POST.get("language")
    selected_features = request.POST.getlist("features")
    primary_color = request.POST.get("primary_color", "#2563EB")
    secondary_color = request.POST.get("secondary_color", "#0D9488")
    programs = {
        "school": {"name": "إدارة المدارس", "price": 10, "days": 3},
        "clinic": {"name": "إدارة العيادات", "price": 20, "days": 3},
        "inventory": {"name": "إدارة المخازن", "price": 5, "days": 2},
        "company": {"name": "إدارة الشركات", "price": 15, "days": 4},
        "finance": {"name": "الإدارة المالية", "price": 8, "days": 3},
        "training": {"name": "إدارة مراكز التدريب", "price": 5, "days": 2},
    }

    features = {
        "reports": {"name": "تقارير وإحصائيات متقدمة", "price": 3, "days": 1},
        "notifications": {"name": "نظام الإشعارات والتنبيهات", "price": 2, "days": 1},
        "users": {"name": "إدارة المستخدمين والصلاحيات", "price": 3, "days": 1},
        "backup": {"name": "النسخ الاحتياطي واستعادة البيانات", "price": 2, "days": 1},
        "ai": {"name": "مساعد ذكاء اصطناعي", "price": 10, "days": 3},
        "payments": {"name": "إدارة المدفوعات والفواتير", "price": 5, "days": 2},
    }
    selected_modules = request.POST.getlist("modules")
    if program_id not in programs:
        messages.error(request, "اختيار البرنامج غير صحيح.")
        return redirect("configurator")

    if build_type not in ["template", "custom"]:
        messages.error(request, "اختيار نوع البناء غير صحيح.")
        return redirect("configurator")
    available_modules = {
    module["id"]: module
    for module in PROGRAM_MODULES[program_id]
}

    selected_modules = [
        module_id
        for module_id in selected_modules
        if module_id in available_modules
    ]
    platform_options = {
        "desktop": {"name": "Desktop", "price": 0, "days": 0},
        "web": {"name": "Web", "price": 10, "days": 2},
        "mobile": {"name": "Mobile", "price": 15, "days": 3},
    }

    language_options = {
        "ar": {"name": "العربية", "price": 0, "days": 0},
        "en": {"name": "الإنجليزية", "price": 3, "days": 1},
        "both": {"name": "العربية والإنجليزية", "price": 5, "days": 1},
    }

    if platform not in platform_options or language not in language_options:
        messages.error(request, "اختيار المنصة أو اللغة غير صحيح.")
        return redirect("configurator")

    total_price = programs[program_id]["price"]
    total_days = programs[program_id]["days"]

    total_price += 15 if build_type == "custom" else 0
    total_days += 3 if build_type == "custom" else 0

    total_price += platform_options[platform]["price"]
    total_days += platform_options[platform]["days"]

    total_price += language_options[language]["price"]
    total_days += language_options[language]["days"]

    chosen_features = []

    for feature_id in selected_features:
        if feature_id in features:
            feature = features[feature_id]
            chosen_features.append(feature)
            total_price += feature["price"]
            total_days += feature["days"]
    chosen_modules = []

    for module_id in selected_modules:
        module = available_modules[module_id]
        chosen_modules.append(module)
        total_price += module["price"]
        total_days += module["days"]
    context = {
        "program": programs[program_id]["name"],
        "build_type": "مخصص بالكامل" if build_type == "custom" else "جاهز قابل للتخصيص",
        "platform": platform_options[platform]["name"],
        "language": language_options[language]["name"],
        "features": chosen_features,
        "total_price": total_price,
        "total_days": total_days,
        "modules": chosen_modules,
        "primary_color": primary_color,
        "secondary_color": secondary_color,
    }

    request.session["pending_order"] = {
        "program": program_id,
        "build_type": build_type,
        "platform": platform,
        "language": language,
        "features": [f for f in selected_features if f in features],
        "total_price": total_price,
        "total_days": total_days,
        "modules": selected_modules,
        "primary_color": primary_color,
        "secondary_color": secondary_color,
    }

    return render(request, "products/review_order.html", context)




@login_required
def confirm_order(request):

    if request.method != "POST":
        return redirect("configurator")

    order_data = request.session.get("pending_order")

    if not order_data:
        messages.error(request, "لم يتم العثور على بيانات الطلب.")
        return redirect("configurator")

    from orders.models import Order

    order = Order.objects.create(
        customer=request.user,
        program=order_data["program"],
        build_type=order_data["build_type"],
        platform=order_data["platform"],
        language=order_data["language"],
        primary_color=order_data.get("primary_color", "#2563EB"),
        secondary_color=order_data.get("secondary_color", "#0D9488"),
        features=order_data["features"],
        total_price=order_data["total_price"],
        estimated_days=order_data["total_days"],
        status="awaiting_payment",
        modules=order_data.get("modules", []),
    )

    request.session["current_order_id"] = order.id

    return redirect("payment_methods")

@login_required
def payment_methods(request):

    order_id = request.session.get("current_order_id")

    if not order_id:
        return redirect("configurator")

    from orders.models import Order

    try:
        order = Order.objects.get(
            id=order_id,
            customer=request.user
        )
    except Order.DoesNotExist:
        messages.error(request, "الطلب غير موجود.")
        return redirect("configurator")

    return render(
        request,
        "products/payment_methods.html",
        {"order": order}
    )
from decimal import Decimal, ROUND_HALF_UP
from orders.models import Order, Payment
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages


@login_required
def select_payment(request):

    if request.method != "POST":
        return redirect("configurator")

    payment_method = request.POST.get("payment_method")

    # Orange Cash فقط متاح حاليًا
    if payment_method != "orange_cash":
        messages.error(request, "طريقة الدفع المتاحة حاليًا هي Orange Cash فقط.")
        return redirect("configurator")

    order_id = request.session.get("current_order_id")

    if not order_id:
        messages.error(request, "لم يتم العثور على الطلب.")
        return redirect("configurator")

    order = get_object_or_404(
        Order,
        id=order_id,
        customer=request.user
    )

    exchange_rate = Decimal("54.30")

    deposit_amount = (
        order.total_price * Decimal("0.20")
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    deposit_amount_egp = (
        deposit_amount * exchange_rate
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    order.payment_method = payment_method
    order.status = "awaiting_payment"
    order.save(update_fields=["payment_method", "status"])

    payment, created = Payment.objects.get_or_create(
        order=order,
        payment_type="deposit",
        status="pending",
        defaults={
            "amount": deposit_amount,
            "exchange_rate": exchange_rate,
            "amount_egp": deposit_amount_egp,
            "payment_method": payment_method,
        }
    )

    if not created and not payment.proof_image:
        payment.amount = deposit_amount
        payment.exchange_rate = exchange_rate
        payment.amount_egp = deposit_amount_egp
        payment.payment_method = payment_method

        payment.save(update_fields=[
            "amount",
            "exchange_rate",
            "amount_egp",
            "payment_method"
        ])

    return render(request, "orders/payment_instructions.html", {
        "order": order,
        "payment": payment,
        "payment_method": payment_method,
        "wallet_number": "01286822485",
    })

