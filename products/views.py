from decimal import Decimal, ROUND_HALF_UP
from ai_factory.models import AIProjectPlan
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404

from products.models import ManagementProgram, ProgramFeature
from orders.models import Order, Payment


ZERO = Decimal("0.00")
ONE = Decimal("1.0000")
EXCHANGE_RATE = Decimal("54.30")


def money(value):
    return Decimal(str(value or 0)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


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


def calculate_order(program, build_type, platform, language, features):
    total_price = money(program.base_price_egp)
    total_days = 1

    total_price += BUILD_OPTIONS[build_type]["price"]
    total_days += BUILD_OPTIONS[build_type]["days"]

    total_price += PLATFORM_OPTIONS[platform]["price"]
    total_days += PLATFORM_OPTIONS[platform]["days"]

    total_price += LANGUAGE_OPTIONS[language]["price"]
    total_days += LANGUAGE_OPTIONS[language]["days"]

    for feature in features:
        total_price += money(feature.additional_price_egp)
        total_days += 1

    return money(total_price), total_days


def configurator(request):
    database_programs = (
        ManagementProgram.objects
        .filter(is_active=True)
        .select_related("category")
        .order_by("category__sort_order", "sort_order", "name")
    )

    programs = []

    for program in database_programs:
        programs.append({
            "id": program.id,
            "name": program.name,
            "description": program.description,
            "price": money(program.base_price_egp),
            "days": 1,
            "icon": program.category.icon or "💻",
        })

    database_features = (
        ProgramFeature.objects
        .filter(
            is_active=True,
            program__is_active=True,
            is_optional=True,
        )
        .order_by("sort_order", "name", "id")
    )

    features = []
    seen_features = set()

    for feature in database_features:
        if feature.name in seen_features:
            continue

        seen_features.add(feature.name)

        features.append({
            "id": feature.id,
            "name": feature.name,
            "price": money(feature.additional_price_egp),
            "days": 1,
        })

    return render(request, "products/configurator.html", {
        "programs": programs,
        "features": features,
    })



def review_order(request):
    if request.method != "POST":
        return redirect("configurator")

    program_id = request.POST.get("program")
    build_type = request.POST.get("build_type")
    platform = request.POST.get("platform")
    language = request.POST.get("language")

    selected_feature_ids = request.POST.getlist("features")

    primary_color = request.POST.get(
        "primary_color", "#2563EB"
    )
    secondary_color = request.POST.get(
        "secondary_color", "#0D9488"
    )

    customer_notes = request.POST.get(
        "customer_notes", ""
    ).strip()[:5000]

    # التحقق من نوع التنفيذ والمنصة واللغة
    if build_type not in BUILD_OPTIONS:
        messages.error(request, "اختيار نوع التنفيذ غير صحيح.")
        return redirect("configurator")

    if platform not in PLATFORM_OPTIONS:
        messages.error(request, "اختيار المنصة غير صحيح.")
        return redirect("configurator")

    if language not in LANGUAGE_OPTIONS:
        messages.error(request, "اختيار اللغة غير صحيح.")
        return redirect("configurator")

    # التحقق من البرنامج
    program = get_object_or_404(
        ManagementProgram,
        id=program_id,
        is_active=True,
    )

    if program.base_price_egp is None:
        messages.error(request, "سعر البرنامج غير محدد حاليًا.")
        return redirect("configurator")

    # التأكد أن الإضافات المرسلة موجودة ونشطة
    submitted_features = ProgramFeature.objects.filter(
        id__in=selected_feature_ids,
        is_active=True,
        is_optional=True,
        program__is_active=True,
    )

    submitted_names = list(
        submitted_features.values_list("name", flat=True)
    )

    # رفض IDs غير الصحيحة أو المكررة
    if (
        len(selected_feature_ids) != submitted_features.count()
        or len(submitted_names) != len(set(submitted_names))
    ):
        messages.error(
            request,
            "يوجد اختيار إضافة غير صحيح. برجاء إعادة المحاولة."
        )
        return redirect("configurator")

    # جلب الإضافات المطابقة للبرنامج المختار بالاسم
    selected_features = list(
        ProgramFeature.objects.filter(
            program=program,
            is_active=True,
            is_optional=True,
            name__in=submitted_names,
        ).order_by("sort_order", "id")
    )

    if len(selected_features) != len(submitted_names):
        messages.error(
            request,
            "بعض الإضافات غير متاحة لهذا البرنامج."
        )
        return redirect("configurator")

    # حساب السعر والمدة من قاعدة البيانات
    total_price, total_days = calculate_order(
        program,
        build_type,
        platform,
        language,
        selected_features,
    )

    if total_price <= ZERO:
        messages.error(request, "تعذر حساب سعر الطلب.")
        return redirect("configurator")

    chosen_features = [
        {
            "id": feature.id,
            "name": feature.name,
            "price": money(feature.additional_price_egp),
            "days": 1,
        }
        for feature in selected_features
    ]

    # حفظ الطلب المؤقت في الجلسة
    request.session["pending_order"] = {
        "program": program.name,
        "program_id": program.id,
        "build_type": build_type,
        "platform": platform,
        "language": language,
        "features": [
            feature.id for feature in selected_features
        ],
        "total_price": str(total_price),
        "total_days": total_days,
        "primary_color": primary_color,
        "secondary_color": secondary_color,
        "customer_notes": customer_notes,
    }

    context = {
        "program": program.name,
        "build_type": BUILD_OPTIONS[build_type]["name"],
        "platform": PLATFORM_OPTIONS[platform]["name"],
        "language": LANGUAGE_OPTIONS[language]["name"],
        "features": chosen_features,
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

@login_required
@transaction.atomic
def confirm_order(request):
    if request.method != "POST":
        return redirect("configurator")

    order_data = request.session.get("pending_order")

    if not order_data:
        messages.error(request, "لم يتم العثور على بيانات الطلب.")
        return redirect("configurator")

    program = get_object_or_404(
        ManagementProgram,
        id=order_data.get("program_id"),
        is_active=True,
    )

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

    feature_ids = order_data.get("features", [])

    selected_features = list(
        ProgramFeature.objects.filter(
            program=program,
            is_active=True,
            is_optional=True,
            id__in=feature_ids,
        ).order_by("sort_order", "id")
    )

    if len(selected_features) != len(feature_ids):
        messages.error(
            request,
            "تغيرت الإضافات المتاحة. برجاء إعادة تصميم البرنامج."
        )
        request.session.pop("pending_order", None)
        return redirect("configurator")

    total_price, total_days = calculate_order(
        program,
        build_type,
        platform,
        language,
        selected_features,
    )

    order = Order.objects.create(
        customer=request.user,
        program=program.name,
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
        # إنشاء مشروع تلقائي في مركز AI Factory
    project_features = [
        feature.name for feature in selected_features
    ]

    project_request = (
        f"برنامج الإدارة المطلوب: {program.name}\n"
        f"نوع التنفيذ: {build_type}\n"
        f"المنصة: {platform}\n"
        f"اللغة: {language}\n"
        f"المميزات المطلوبة: {', '.join(project_features)}\n"
        f"ملاحظات العميل: {order.customer_notes}"
    )

    AIProjectPlan.objects.create(
        customer=request.user,
        project_name=f"{program.name} - طلب #{order.id}",
        original_request=project_request,
        description=(
            f"مشروع لإنشاء {program.name} "
            f"بناءً على إعدادات العميل والميزات المختارة."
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
            "طريقة الدفع المتاحة حاليًا هي Orange Cash فقط."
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
