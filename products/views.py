from decimal import Decimal, ROUND_HALF_UP

from ai_factory.models import AIProjectPlan
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction, connection
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404

from products.models import (
    ProgramCategory,
    ManagementProgram,
    ProgramFeature,
)
from orders.models import Order, Payment


ZERO = Decimal("0.00")
ONE = Decimal("1.0000")
EXCHANGE_RATE = Decimal("54.30")


def money(value):
    return Decimal(str(value or 0)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


# =========================================================
# 1. البيانات الثابتة للبرامج
# =========================================================

PROGRAMS = {
    "التعليم والتدريب": [
        ("إدارة المدارس", "school", 200),
        ("إدارة الجامعات والكليات", None, 400),
        ("إدارة الحضانات", None, 150),
        ("إدارة مراكز الدروس", None, 150),
        ("إدارة الأكاديميات", None, 200),
        ("إدارة مراكز التدريب والكورسات", "training", 200),
    ],

    "الطب والرعاية الصحية": [
        ("إدارة المستشفيات", None, 800),
        ("إدارة العيادات الطبية", "clinic", 400),
        ("إدارة المراكز الطبية", None, 400),
        ("إدارة معامل التحاليل", None, 300),
        ("إدارة مراكز الأشعة", None, 400),
        ("إدارة الصيدليات", None, 250),
        ("إدارة مراكز العلاج الطبيعي", None, 250),
        ("إدارة مراكز الأسنان", None, 250),
        ("إدارة مراكز التجميل", None, 300),
    ],

    "التجارة والمبيعات والمخازن": [
        ("إدارة المخازن والمستودعات", "inventory", 300),
        ("إدارة المحلات التجارية", None, 200),
        ("إدارة السوبر ماركت", None, 300),
        ("إدارة شركات التوزيع", None, 500),
        ("إدارة المبيعات", None, 250),
        ("إدارة المشتريات", None, 250),
        ("إدارة نقاط البيع POS", None, 250),
        ("إدارة الموردين والعملاء", None, 200),
        ("إدارة المعارض", None, 250),
        ("إدارة التجارة الإلكترونية", None, 400),
    ],

    "الشركات والموارد البشرية": [
        ("إدارة الشركات والمؤسسات", "company", 600),
        ("إدارة الموظفين", None, 250),
        ("إدارة الحضور والانصراف", None, 200),
        ("إدارة الرواتب", None, 250),
        ("إدارة الإجازات", None, 150),
        ("إدارة المهام والمشروعات", None, 300),
        ("إدارة العملاء CRM", None, 350),
        ("إدارة علاقات الموردين", None, 200),
        ("إدارة الفروع", None, 300),
        ("إدارة العقود", None, 250),
    ],

    "الحسابات والمالية": [
        ("المحاسبة العامة", "finance", 400),
        ("إدارة الحسابات اليومية", None, 200),
        ("إدارة المصروفات والإيرادات", None, 200),
        ("إدارة الفواتير", None, 200),
        ("إدارة الضرائب", None, 250),
        ("إدارة الخزينة والبنوك", None, 400),
        ("إدارة الميزانيات", None, 300),
        ("إدارة الأقساط والتحصيل", None, 250),
        ("إدارة المستحقات والمديونيات", None, 250),
    ],

    "المطاعم والفنادق والسياحة": [
        ("إدارة المطاعم", None, 300),
        ("إدارة الكافيهات", None, 300),
        ("إدارة الفنادق", None, 600),
        ("إدارة الشقق الفندقية", None, 400),
        ("إدارة الحجوزات", None, 250),
        ("إدارة شركات السياحة", None, 400),
        ("إدارة خدمات التوصيل", None, 250),
        ("إدارة قوائم الطعام والطلبات", None, 200),
    ],

    "العقارات والمقاولات": [
        ("إدارة العقارات", None, 500),
        ("إدارة الوحدات السكنية", None, 300),
        ("إدارة الإيجارات", None, 250),
        ("إدارة المبيعات العقارية", None, 400),
        ("إدارة شركات المقاولات", None, 700),
        ("إدارة مواقع البناء", None, 500),
        ("إدارة المشروعات الهندسية", None, 500),
        ("إدارة الصيانة", None, 250),
    ],

    "النقل والشحن والخدمات اللوجستية": [
        ("إدارة شركات الشحن", None, 500),
        ("إدارة أسطول السيارات", None, 400),
        ("إدارة السائقين", None, 200),
        ("إدارة شركات النقل", None, 500),
        ("إدارة الطلبيات والتوصيل", None, 300),
        ("إدارة المخازن اللوجستية", None, 400),
        ("إدارة الشحنات", None, 300),
    ],

    "الصناعة والإنتاج والزراعة": [
        ("إدارة المصانع", None, 800),
        ("إدارة خطوط الإنتاج", None, 600),
        ("إدارة التصنيع", None, 600),
        ("إدارة المواد الخام", None, 400),
        ("إدارة الجودة", None, 400),
        ("إدارة الصيانة الصناعية", None, 400),
        ("إدارة المزارع", None, 400),
        ("إدارة الثروة الحيوانية", None, 350),
        ("إدارة المحاصيل الزراعية", None, 300),
    ],

    "الخدمات والمجالات المتخصصة": [
        ("إدارة مراكز الصيانة والإصلاح", None, 300),
        ("إدارة شركات النظافة", None, 250),
        ("إدارة شركات الأمن والحراسة", None, 400),
        ("إدارة مراكز خدمة العملاء", None, 300),
        ("إدارة مكاتب المحاماة", None, 300),
        ("إدارة المكاتب الهندسية", None, 400),
        ("إدارة الجمعيات والمؤسسات الخيرية", None, 250),
        ("إدارة النوادي الرياضية", None, 400),
        ("إدارة الجيم ومراكز اللياقة", None, 300),
        ("إدارة صالونات الحلاقة والتجميل", None, 200),
        ("إدارة المغاسل", None, 200),
        ("إدارة مراكز السيارات", None, 350),
        ("إدارة ورش التصنيع", None, 400),
        ("إدارة شركات التسويق", None, 350),
    ],

    "المزارع والثروة الحيوانية والداجنة": [
        ("إدارة مزارع الدواجن", None, 350),
        ("إدارة مزارع المواشي", None, 400),
        ("إدارة مزارع الأغنام والماعز", None, 350),
        ("إدارة مزارع الأسماك", None, 400),
        ("إدارة مزارع الأرانب", None, 300),
        ("إدارة محلات الأعلاف", None, 250),
        ("إدارة محلات مستلزمات الزراعة", None, 250),
    ],

    "الأعمال الحرة والخدمات المهنية": [
        ("إدارة الأعمال الحرة والمستقلين", None, 250),
        ("إدارة مكاتب الترجمة", None, 250),
        ("إدارة مكاتب الطباعة والتصوير", None, 250),
        ("إدارة شركات الدعاية والإعلان", None, 350),
        ("إدارة مكاتب الاستيراد والتصدير", None, 450),
        ("إدارة مراكز التدريب المهني", None, 300),
        ("إدارة خدمات التوصيل المستقلة", None, 250),
        ("إدارة الورش الحرفية", None, 300),
    ],

    "المكتبات ودور النشر": [
        ("إدارة المكتبات التعليمية", None, 200),
        ("إدارة المكتبات العامة", None, 250),
        ("إدارة مكتبات الجامعات", None, 300),
        ("إدارة مكتبات المدارس", None, 200),
        ("إدارة المكتبات الإلكترونية", None, 350),
        ("إدارة استعارة وإعارة الكتب", None, 200),
        ("إدارة دور النشر", None, 400),
        ("إدارة مخازن الكتب والموزعين", None, 300),
        ("إدارة معارض الكتب", None, 300),
        ("إدارة المكتبات التجارية", None, 250),
    ],
}


# =========================================================
# 2. الإضافات الثابتة
# =========================================================

FEATURES = [
    ("تقارير وإحصائيات متقدمة", Decimal("100.00")),
    ("نظام الإشعارات والتنبيهات", Decimal("100.00")),
    ("إدارة المستخدمين والصلاحيات", Decimal("100.00")),
    ("النسخ الاحتياطي واستعادة البيانات", Decimal("100.00")),
    ("مساعد الذكاء الاصطناعي", Decimal("200.00")),
    ("إدارة المدفوعات والفواتير", Decimal("100.00")),
    ("لوحة تحكم المدير Dashboard متقدمة", Decimal("80.00")),
    ("طباعة التقارير والفواتير PDF", Decimal("50.00")),
    ("استيراد وتصدير Excel", Decimal("50.00")),
    ("نظام صلاحيات متقدم", Decimal("50.00")),
    ("التنبيهات", Decimal("50.00")),
]


CATEGORY_ICONS = {
    "التعليم والتدريب": "🎓",
    "الطب والرعاية الصحية": "🏥",
    "التجارة والمبيعات والمخازن": "🛒",
    "الشركات والموارد البشرية": "🏢",
    "الحسابات والمالية": "💰",
    "المطاعم والفنادق والسياحة": "🍽️",
    "العقارات والمقاولات": "🏗️",
    "النقل والشحن والخدمات اللوجستية": "🚚",
    "الصناعة والإنتاج والزراعة": "🏭",
    "الخدمات والمجالات المتخصصة": "⚙️",
    "المزارع والثروة الحيوانية والداجنة": "🌾",
    "الأعمال الحرة والخدمات المهنية": "💼",
    "المكتبات ودور النشر": "📚",
}


# إنشاء مفاتيح ثابتة للبرامج
PROGRAM_CATALOG = {}
PROGRAM_LOOKUP = {}

program_index = 0

for category_name, category_programs in PROGRAMS.items():
    for name, legacy_code, price in category_programs:
        program_index += 1
        key = f"program-{program_index}"

        item = {
            "id": key,
            "key": key,
            "name": name,
            "category": category_name,
            "description": f"برنامج {name} لتنظيم وإدارة العمل.",
            "price": money(price),
            "days": 1,
            "icon": CATEGORY_ICONS.get(category_name, "💻"),
            "legacy_code": legacy_code,
        }

        PROGRAM_CATALOG[key] = item
        PROGRAM_LOOKUP[name] = item


FEATURE_CATALOG = {}

for index, (name, price) in enumerate(FEATURES, start=1):
    key = f"feature-{index}"

    FEATURE_CATALOG[key] = {
        "id": key,
        "key": key,
        "name": name,
        "price": money(price),
        "days": 1,
    }


# =========================================================
# 3. خيارات التنفيذ والمنصة واللغة
# =========================================================

BUILD_OPTIONS = {
    "template": {
        "name": "جاهز قابل للتخصيص",
        "price": Decimal("0.00"),
        "days": 0,
    },
    "custom": {
        "name": "مخصص بالكامل",
        "price": Decimal("50.00"),
        "days": 3,
    },
}


PLATFORM_OPTIONS = {
    "desktop": {
        "name": "Desktop",
        "price": Decimal("0.00"),
        "days": 0,
    },
    "web": {
        "name": "Web",
        "price": Decimal("150.00"),
        "days": 2,
    },
    "mobile": {
        "name": "Mobile",
        "price": Decimal("250.00"),
        "days": 3,
    },
    "web_mobile": {
        "name": "Web + Mobile",
        "price": Decimal("350.00"),
        "days": 4,
    },
}


LANGUAGE_OPTIONS = {
    "ar": {
        "name": "العربية",
        "price": Decimal("0.00"),
        "days": 0,
    },
    "en": {
        "name": "الإنجليزية",
        "price": Decimal("0.00"),
        "days": 0,
    },
    "both": {
        "name": "العربية والإنجليزية",
        "price": Decimal("50.00"),
        "days": 1,
    },
}


# =========================================================
# 4. حساب التكلفة
# =========================================================

def calculate_order(
    program_price,
    build_type,
    platform,
    language,
    selected_features,
):
    total_price = money(program_price)
    total_days = 1

    total_price += BUILD_OPTIONS[build_type]["price"]
    total_days += BUILD_OPTIONS[build_type]["days"]

    total_price += PLATFORM_OPTIONS[platform]["price"]
    total_days += PLATFORM_OPTIONS[platform]["days"]

    total_price += LANGUAGE_OPTIONS[language]["price"]
    total_days += LANGUAGE_OPTIONS[language]["days"]

    for feature in selected_features:
        total_price += money(feature["price"])
        total_days += 1

    return money(total_price), total_days


# =========================================================
# 5. إنشاء سجلات قاعدة البيانات عند تأكيد الطلب
# =========================================================

def save_catalog_to_database(program_data, selected_features):
    category, _ = ProgramCategory.objects.get_or_create(
        name=program_data["category"],
        defaults={
            "sort_order": list(PROGRAMS.keys()).index(
                program_data["category"]
            ) + 1,
            "is_active": True,
        },
    )

    program_defaults = {
        "category": category,
        "base_price_egp": program_data["price"],
        "description": program_data["description"],
        "is_active": True,
    }

    legacy_code = program_data.get("legacy_code")

    if legacy_code:
        program = ManagementProgram.objects.filter(
            legacy_code=legacy_code
        ).first()

        if program is None:
            program = ManagementProgram.objects.create(
                name=program_data["name"],
                legacy_code=legacy_code,
                **program_defaults,
            )
    else:
        program, _ = ManagementProgram.objects.get_or_create(
            category=category,
            name=program_data["name"],
            defaults=program_defaults,
        )

    saved_features = []

    for index, feature_data in enumerate(selected_features, start=1):
        feature, _ = ProgramFeature.objects.get_or_create(
            program=program,
            name=feature_data["name"],
            defaults={
                "additional_price_egp": feature_data["price"],
                "is_active": True,
                "is_optional": True,
                "sort_order": index,
            },
        )

        saved_features.append(feature)

    return program, saved_features


# =========================================================
# 6. صفحة تصميم البرنامج
# =========================================================

def configurator(request):
    programs = list(PROGRAM_CATALOG.values())
    features = list(FEATURE_CATALOG.values())

    return render(
        request,
        "products/configurator.html",
        {
            "programs": programs,
            "features": features,
            "categories_count": len(PROGRAMS),
        },
    )


# =========================================================
# 7. مراجعة الطلب
# =========================================================

def review_order(request):
    if request.method != "POST":
        return redirect("configurator")

    program_key = request.POST.get("program")
    build_type = request.POST.get("build_type")
    platform = request.POST.get("platform")
    language = request.POST.get("language")

    selected_feature_keys = request.POST.getlist("features")

    primary_color = request.POST.get(
        "primary_color", "#2563EB"
    )
    secondary_color = request.POST.get(
        "secondary_color", "#0D9488"
    )

    customer_notes = request.POST.get(
        "customer_notes", ""
    ).strip()[:5000]

    if build_type not in BUILD_OPTIONS:
        messages.error(request, "اختيار نوع التنفيذ غير صحيح.")
        return redirect("configurator")

    if platform not in PLATFORM_OPTIONS:
        messages.error(request, "اختيار المنصة غير صحيح.")
        return redirect("configurator")

    if language not in LANGUAGE_OPTIONS:
        messages.error(request, "اختيار اللغة غير صحيح.")
        return redirect("configurator")

    program = PROGRAM_CATALOG.get(program_key)

    if not program:
        messages.error(request, "البرنامج المختار غير صحيح.")
        return redirect("configurator")

    if len(selected_feature_keys) != len(set(selected_feature_keys)):
        messages.error(request, "تم إرسال إضافة مكررة.")
        return redirect("configurator")

    selected_features = []

    for key in selected_feature_keys:
        feature = FEATURE_CATALOG.get(key)

        if not feature:
            messages.error(request, "يوجد اختيار إضافة غير صحيح.")
            return redirect("configurator")

        selected_features.append(feature)

    total_price, total_days = calculate_order(
        program["price"],
        build_type,
        platform,
        language,
        selected_features,
    )

    if total_price <= ZERO:
        messages.error(request, "تعذر حساب سعر الطلب.")
        return redirect("configurator")

    request.session["pending_order"] = {
        "program_key": program_key,
        "build_type": build_type,
        "platform": platform,
        "language": language,
        "features": selected_feature_keys,
        "total_price": str(total_price),
        "total_days": total_days,
        "primary_color": primary_color,
        "secondary_color": secondary_color,
        "customer_notes": customer_notes,
    }

    context = {
        "program": program["name"],
        "build_type": BUILD_OPTIONS[build_type]["name"],
        "platform": PLATFORM_OPTIONS[platform]["name"],
        "language": LANGUAGE_OPTIONS[language]["name"],
        "features": selected_features,
        "total_price": total_price,
        "total_days": total_days,
        "primary_color": primary_color,
        "secondary_color": secondary_color,
        "customer_notes": customer_notes,
    }

    return render(
        request,
        "products/review_order.html",
        context,
    )


# =========================================================
# 8. تأكيد الطلب وإنشاء مشروع AI Factory
# =========================================================

@login_required
@transaction.atomic
def confirm_order(request):
    if request.method != "POST":
        return redirect("configurator")

    order_data = request.session.get("pending_order")

    if not order_data:
        messages.error(request, "لم يتم العثور على بيانات الطلب.")
        return redirect("configurator")

    program = PROGRAM_CATALOG.get(
        order_data.get("program_key")
    )

    if not program:
        messages.error(request, "البرنامج المطلوب غير موجود.")
        request.session.pop("pending_order", None)
        return redirect("configurator")

    build_type = order_data.get("build_type")
    platform = order_data.get("platform")
    language = order_data.get("language")

    if (
        build_type not in BUILD_OPTIONS
        or platform not in PLATFORM_OPTIONS
        or language not in LANGUAGE_OPTIONS
    ):
        messages.error(request, "بيانات الطلب غير صحيحة.")
        request.session.pop("pending_order", None)
        return redirect("configurator")

    feature_keys = order_data.get("features", [])

    if len(feature_keys) != len(set(feature_keys)):
        messages.error(request, "بيانات الإضافات غير صحيحة.")
        request.session.pop("pending_order", None)
        return redirect("configurator")

    selected_features = []

    for key in feature_keys:
        feature = FEATURE_CATALOG.get(key)

        if not feature:
            messages.error(request, "إحدى الإضافات لم تعد متاحة.")
            request.session.pop("pending_order", None)
            return redirect("configurator")

        selected_features.append(feature)

    total_price, total_days = calculate_order(
        program["price"],
        build_type,
        platform,
        language,
        selected_features,
    )

    # إنشاء سجلات قاعدة البيانات عند الحاجة
    database_program, database_features = save_catalog_to_database(
        program,
        selected_features,
    )

    feature_ids = [
        feature.id for feature in database_features
    ]

    order = Order.objects.create(
        customer=request.user,
        program=program["name"],
        build_type=build_type,
        platform=platform,
        language=language,
        primary_color=order_data.get(
            "primary_color", "#2563EB"
        ),
        secondary_color=order_data.get(
            "secondary_color", "#0D9488"
        ),
        features=feature_ids,
        customer_notes=order_data.get("customer_notes", ""),
        total_price=total_price,
        currency="EGP",
        estimated_days=total_days,
        status="awaiting_payment",
        modules=[],
    )

    project_features = [
        feature["name"] for feature in selected_features
    ]

    project_request = (
        f"برنامج الإدارة المطلوب: {program['name']}\n"
        f"نوع التنفيذ: {build_type}\n"
        f"المنصة: {platform}\n"
        f"اللغة: {language}\n"
        f"المميزات المطلوبة: {', '.join(project_features)}\n"
        f"ملاحظات العميل: {order.customer_notes}"
    )

    AIProjectPlan.objects.create(
        customer=request.user,
        project_name=f"{program['name']} - طلب #{order.id}",
        original_request=project_request,
        description=(
            f"مشروع لإنشاء {program['name']} "
            "بناءً على إعدادات العميل والميزات المختارة."
        ),
        technologies=[platform, language],
        database="",
        features=project_features,
        assumptions=[],
        estimated_complexity="",
        template_or_scratch=build_type,
        estimated_cost=0,
        status="pending",
    )

    request.session["current_order_id"] = order.id
    request.session.pop("pending_order", None)

    return redirect("payment_methods")


# =========================================================
# 9. طرق الدفع
# =========================================================

@login_required
def payment_methods(request):
    order_id = request.session.get("current_order_id")

    if not order_id:
        return redirect("configurator")

    order = get_object_or_404(
        Order,
        id=order_id,
        customer=request.user,
    )

    return render(
        request,
        "products/payment_methods.html",
        {"order": order},
    )


@login_required
def select_payment(request):
    if request.method != "POST":
        return redirect("configurator")

    payment_method = request.POST.get("payment_method")

    if payment_method != "orange_cash":
        messages.error(
            request,
            "طريقة الدفع المتاحة حاليًا هي Orange Cash فقط.",
        )
        return redirect("payment_methods")

    order_id = request.session.get("current_order_id")

    if not order_id:
        messages.error(request, "لم يتم العثور على الطلب.")
        return redirect("configurator")

    order = get_object_or_404(
        Order,
        id=order_id,
        customer=request.user,
    )

    deposit_amount = money(
        order.total_price * Decimal("0.20")
    )

    if order.currency == "EGP":
        exchange_rate = ONE
        amount_egp = deposit_amount
    else:
        exchange_rate = EXCHANGE_RATE
        amount_egp = money(deposit_amount * exchange_rate)

    order.payment_method = payment_method
    order.status = "awaiting_payment"
    order.save(update_fields=["payment_method", "status"])

    payment, created = Payment.objects.get_or_create(
        order=order,
        payment_type="deposit",
        status="pending",
        defaults={
            "amount": deposit_amount,
            "currency": order.currency,
            "exchange_rate": exchange_rate,
            "amount_egp": amount_egp,
            "payment_method": payment_method,
        },
    )

    if not created and not payment.proof_image:
        payment.amount = deposit_amount
        payment.currency = order.currency
        payment.exchange_rate = exchange_rate
        payment.amount_egp = amount_egp
        payment.payment_method = payment_method

        payment.save(update_fields=[
            "amount",
            "currency",
            "exchange_rate",
            "amount_egp",
            "payment_method",
        ])

    return render(
        request,
        "orders/payment_instructions.html",
        {
            "order": order,
            "payment": payment,
            "payment_method": payment_method,
            "wallet_number": "01286822485",
        },
    )


# =========================================================
# 10. تشخيص قاعدة البيانات
# =========================================================

@staff_member_required
def database_diagnostic(request):
    categories = ProgramCategory.objects.count()
    programs = ManagementProgram.objects.count()

    active_programs = ManagementProgram.objects.filter(
        is_active=True
    ).count()

    inactive_programs = ManagementProgram.objects.filter(
        is_active=False
    ).count()

    missing_prices = ManagementProgram.objects.filter(
        Q(base_price_egp__isnull=True)
    ).count()

    features = ProgramFeature.objects.count()

    active_features = ProgramFeature.objects.filter(
        is_active=True
    ).count()

    context = {
        "database_vendor": connection.vendor,
        "categories": categories,
        "programs": programs,
        "active_programs": active_programs,
        "inactive_programs": inactive_programs,
        "missing_prices": missing_prices,
        "features": features,
        "active_features": active_features,
        "static_programs": len(PROGRAM_CATALOG),
        "static_categories": len(PROGRAMS),
        "static_features": len(FEATURE_CATALOG),
    }

    return render(
        request,
        "products/database_diagnostic.html",
        context,
    )