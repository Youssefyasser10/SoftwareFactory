from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from decimal import Decimal, ROUND_HALF_UP
from .models import Order, FreeServiceRequest, Payment, OrderProgressUpdate
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db import transaction
from django.db.models import Prefetch


def calculate_payment_amounts(order, percentage):
    exchange_rate = Decimal("54.30")

    amount = (
        order.total_price * percentage
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    if order.currency == "EGP":
        return {
            "currency": "EGP",
            "amount": amount,
            "exchange_rate": Decimal("1.0000"),
            "amount_egp": amount,
        }

    amount_egp = (
        amount * exchange_rate
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    return {
        "currency": "USD",
        "amount": amount,
        "exchange_rate": exchange_rate,
        "amount_egp": amount_egp,
    }



@login_required
def select_payment(request):

    if request.method != "POST":
        return redirect("configurator")

    payment_method = request.POST.get("payment_method")

    wallet_numbers = {
        "orange_cash": "01286822485",
        "vodafone_cash": "0102699227",
    }

    if payment_method not in wallet_numbers:
        messages.error(request, "من فضلك اختر طريقة دفع صحيحة.")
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

    amounts = calculate_payment_amounts(
        order,
        Decimal("0.20")
    )

    order.payment_method = payment_method
    order.status = "awaiting_payment"
    order.save(update_fields=["payment_method", "status"])

    payment, created = Payment.objects.get_or_create(
        order=order,
        payment_type="deposit",
        status="pending",
        defaults={
            **amounts,
            "payment_method": payment_method,
        }
    )

    if not created and not payment.proof_image:
        payment.currency = amounts["currency"]
        payment.amount = amounts["amount"]
        payment.exchange_rate = amounts["exchange_rate"]
        payment.amount_egp = amounts["amount_egp"]
        payment.payment_method = payment_method

        payment.save(update_fields=[
            "currency",
            "amount",
            "exchange_rate",
            "amount_egp",
            "payment_method"
        ])

    return render(request, "orders/payment_instructions.html", {
        "order": order,
        "payment": payment,
        "payment_method": payment_method,
        "wallet_number": wallet_numbers[payment_method],
    })
@login_required
@require_POST
def submit_payment_proof(request, payment_id):

    payment = get_object_or_404(
        Payment,
        id=payment_id,
        order__customer=request.user
    )

    if payment.status not in ["pending", "rejected"]:
        messages.error(request, "لا يمكن تعديل إثبات هذه الدفعة.")
        return redirect("customer_orders")

    if payment.status == "pending" and payment.proof_image:
        messages.error(request, "إثبات الدفع قيد المراجعة بالفعل.")
        return redirect("customer_orders")

    transaction_reference = request.POST.get(
        "transaction_reference", ""
    ).strip()

    proof_image = request.FILES.get("proof_image")

    if not transaction_reference or not proof_image:
        messages.error(request, "أدخل رقم العملية وارفع صورة الإيصال.")
        return redirect("customer_orders")

    if proof_image.size > 5 * 1024 * 1024:
        messages.error(request, "حجم الصورة يجب ألا يتجاوز 5 ميجابايت.")
        return redirect("customer_orders")

    payment.transaction_reference = transaction_reference
    payment.proof_image = proof_image
    payment.status = "pending"
    payment.admin_notes = ""
    payment.verified_at = None

    payment.save(update_fields=[
        "transaction_reference",
        "proof_image",
        "status",
        "admin_notes",
        "verified_at"
    ])

    messages.success(
        request,
        "تم إرسال إثبات الدفع مجددًا بنجاح، وسيتم مراجعته."
    )

    return redirect("customer_orders")
@login_required
def free_services(request):

    if request.method == "POST":
        service_type = request.POST.get("service_type")
        description = request.POST.get("description", "").strip()

        allowed_services = dict(FreeServiceRequest.SERVICE_CHOICES)

        if service_type not in allowed_services:
            messages.error(request, "اختار خدمة صحيحة.")
            return redirect("free_services")

        if not description:
            messages.error(request, "اكتب تفاصيل الخدمة المطلوبة.")
            return redirect("free_services")

        FreeServiceRequest.objects.create(
            customer=request.user,
            service_type=service_type,
            description=description,
        )

        messages.success(request, "تم إرسال طلب الخدمة المجانية بنجاح.")
        return redirect("free_services")

    return render(request, "orders/free_services.html", {
        "services": FreeServiceRequest.SERVICE_CHOICES
    })
@login_required
@require_POST
def update_free_service_status(request, request_id):

    if not request.user.is_superuser and not hasattr(request.user, "profile"):
        messages.error(request, "غير مسموح لك بتنفيذ هذا الإجراء.")
        return redirect("core:home")

    if not request.user.is_superuser and request.user.profile.role != "manager":
        messages.error(request, "غير مسموح لك بتنفيذ هذا الإجراء.")
        return redirect("customer_dashboard")

    service_request = get_object_or_404(
        FreeServiceRequest,
        id=request_id
    )

    new_status = request.POST.get("status")
    allowed_statuses = dict(FreeServiceRequest.STATUS_CHOICES)

    if new_status not in allowed_statuses:
        messages.error(request, "حالة الطلب غير صحيحة.")
        return redirect("manager_free_services")

    service_request.status = new_status
    service_request.save(update_fields=["status"])

    messages.success(request, "تم تحديث حالة طلب الخدمة بنجاح.")

    return redirect("manager_free_services")
@login_required
@require_POST
def deliver_free_service(request, request_id):

    if not request.user.is_superuser and not hasattr(request.user, "profile"):
        messages.error(request, "غير مسموح لك بتنفيذ هذا الإجراء.")
        return redirect("core:home")

    if not request.user.is_superuser and request.user.profile.role != "manager":
        messages.error(request, "غير مسموح لك بتنفيذ هذا الإجراء.")
        return redirect("customer_dashboard")

    service_request = get_object_or_404(
        FreeServiceRequest,
        id=request_id
    )

    delivery_url = request.POST.get("delivery_url", "").strip()
    delivery_notes = request.POST.get("delivery_notes", "").strip()
    delivery_file = request.FILES.get("delivery_file")

    service_request.delivery_url = delivery_url
    service_request.delivery_notes = delivery_notes

    if delivery_file:
        service_request.delivery_file = delivery_file

    if delivery_url or service_request.delivery_file:
        service_request.status = "completed"

    service_request.save()

    messages.success(request, "تم حفظ بيانات التسليم بنجاح.")

    return redirect("manager_free_services")
@login_required
def deliver_free_service_page(request, request_id):

    if not request.user.is_superuser:
        if not hasattr(request.user, "profile") or request.user.profile.role != "manager":
            messages.error(request, "غير مسموح لك بالدخول.")
            return redirect("customer_dashboard")

    service_request = get_object_or_404(
        FreeServiceRequest,
        id=request_id
    )

    return render(
        request,
        "orders/deliver_free_service.html",
        {"service_request": service_request}
    )
@login_required
def customer_free_deliveries(request):

    if request.user.profile.role != "customer":
        return redirect("customer_dashboard")

    deliveries = FreeServiceRequest.objects.filter(
        customer=request.user,
        status="completed"
    ).order_by("-created_at")

    return render(
        request,
        "orders/customer_free_deliveries.html",
        {"deliveries": deliveries}
    )
@login_required
def customer_orders(request):
    orders = Order.objects.filter(
        customer=request.user
    ).order_by("-created_at")

    return render(request, "orders/customer_orders.html", {
        "orders": orders
    })
@login_required
def manager_free_services(request):
    if not request.user.is_superuser and request.user.profile.role != "manager":
        return redirect("accounts:manager_dashboard")

    free_requests = FreeServiceRequest.objects.select_related(
        "customer"
    ).order_by("-created_at")

    return render(
        request,
        "orders/manager_free_services.html",
        {
            "free_requests": free_requests,
        }
    )
@login_required
def manager_payments(request):

    if not request.user.is_superuser:
        if (
            not hasattr(request.user, "profile")
            or request.user.profile.role != "manager"
        ):
            messages.error(request, "غير مسموح لك بالدخول.")
            return redirect("core:home")

    payments = Payment.objects.select_related(
        "order",
        "order__customer"
    ).order_by("-created_at")

    return render(
        request,
        "orders/manager_payments.html",
        {"payments": payments}
    )
@login_required
@require_POST
def review_payment(request, payment_id):

    if not request.user.is_superuser:
        if (
            not hasattr(request.user, "profile")
            or request.user.profile.role != "manager"
        ):
            messages.error(request, "غير مسموح لك بتنفيذ هذا الإجراء.")
            return redirect("core:home")

    action = request.POST.get("action")
    admin_notes = request.POST.get("admin_notes", "").strip()

    if action not in ["verify", "reject"]:
        messages.error(request, "الإجراء غير صحيح.")
        return redirect("manager_payments")

    if action == "reject" and not admin_notes:
        messages.error(request, "اكتب سبب رفض الدفع.")
        return redirect("manager_payments")

    with transaction.atomic():

        payment = get_object_or_404(
            Payment.objects.select_for_update().select_related("order"),
            id=payment_id
        )

        order = payment.order

        if payment.status != "pending" or not payment.proof_image:
            messages.error(
                request,
                "هذه الدفعة غير متاحة للمراجعة أو لم يتم إرفاق إيصال."
            )
            return redirect("manager_payments")

        if action == "verify":

            if payment.payment_type == "final":

                deposit_verified = Payment.objects.filter(
                    order=order,
                    payment_type="deposit",
                    status="verified"
                ).exists()

                if not deposit_verified or order.status != "completed":
                    messages.error(
                        request,
                        "لا يمكن اعتماد الدفعة النهائية قبل تأكيد العربون واكتمال التنفيذ."
                    )
                    return redirect("manager_payments")

                if Payment.objects.filter(
                    order=order,
                    payment_type="final",
                    status="verified"
                ).exclude(id=payment.id).exists():
                    messages.error(
                        request,
                        "تم اعتماد دفعة نهائية لهذا الطلب بالفعل."
                    )
                    return redirect("manager_payments")

            payment.status = "verified"
            payment.verified_at = timezone.now()
            payment.admin_notes = ""

            if payment.payment_type == "final":
                order.status = "paid"
                order.save(update_fields=["status"])

            message = "تم تأكيد استلام الدفعة بنجاح."

        else:
            payment.status = "rejected"
            payment.verified_at = None
            payment.admin_notes = admin_notes

            message = "تم رفض إثبات الدفع وحفظ السبب."

        payment.save(update_fields=[
            "status",
            "verified_at",
            "admin_notes"
        ])

    messages.success(request, message)
    return redirect("manager_payments")

@login_required
def retry_payment(request, payment_id):

    payment = get_object_or_404(
        Payment,
        id=payment_id,
        order__customer=request.user
    )

    if payment.status == "rejected":
        pass

    elif payment.status == "pending" and not payment.proof_image:
        pass

    else:
        messages.error(
            request,
            "هذه الدفعة غير متاحة لإرسال إثبات جديد."
        )
        return redirect("customer_orders")

    wallet_numbers = {
        "orange_cash": "01286822485",
        "vodafone_cash": "0102699227",
    }

    return render(request, "orders/payment_instructions.html", {
        "order": payment.order,
        "payment": payment,
        "payment_method": payment.payment_method,
        "wallet_number": wallet_numbers.get(
            payment.payment_method,
            ""
        ),
    })



@login_required
@require_POST
def request_final_payment(request, order_id):

    if not request.user.is_superuser:
        if (
            not hasattr(request.user, "profile")
            or request.user.profile.role != "manager"
        ):
            messages.error(request, "غير مسموح لك بتنفيذ هذا الإجراء.")
            return redirect("core:home")

    with transaction.atomic():

        order = get_object_or_404(
            Order.objects.select_for_update(),
            id=order_id
        )

        final_payment = Payment.objects.filter(
            order=order,
            payment_type="final"
        ).first()

        if final_payment:
            messages.success(
                request,
                "تم إرسال طلب الدفعة النهائية بالفعل."
            )
            return redirect("manager_orders")

        if order.status != "completed":
            messages.error(
                request,
                "يجب إنهاء تنفيذ البرنامج أولًا."
            )
            return redirect("manager_orders")

        deposit_verified = Payment.objects.filter(
            order=order,
            payment_type="deposit",
            status="verified"
        ).exists()

        if not deposit_verified:
            messages.error(
                request,
                "يجب تأكيد العربون أولًا."
            )
            return redirect("manager_orders")

        amounts = calculate_payment_amounts(
            order,
            Decimal("0.80")
        )

        Payment.objects.create(
            order=order,
            payment_type="final",
            payment_method=order.payment_method,
            status="pending",
            **amounts
        )

    messages.success(
        request,
        f"تم إرسال طلب الدفعة النهائية للطلب #{order.id} بنجاح."
    )

    return redirect("manager_orders")

@login_required
def manager_orders(request):

    if not request.user.is_superuser:
        if (
            not hasattr(request.user, "profile")
            or request.user.profile.role != "manager"
        ):
            messages.error(request, "غير مسموح لك بالدخول.")
            return redirect("core:home")

    orders = Order.objects.select_related(
        "customer"
    ).prefetch_related(
        Prefetch(
            "payments",
            queryset=Payment.objects.filter(
                payment_type="final"
            ).order_by("-created_at"),
            to_attr="final_payments"
        )
    ).order_by("-created_at")

    return render(
        request,
        "orders/manager_orders.html",
        {"orders": orders}
    )
@login_required
@require_POST
def update_order_status(request, order_id):

    if not request.user.is_superuser:
        if not hasattr(request.user, "profile") or request.user.profile.role != "manager":
            messages.error(request, "غير مسموح لك بتنفيذ هذا الإجراء.")
            return redirect("core:home")

    order = get_object_or_404(Order, id=order_id)

    new_status = request.POST.get("status")

    allowed_statuses = [
        "in_progress",
        "completed",
    ]

    if new_status not in allowed_statuses:
        messages.error(request, "حالة الطلب غير صحيحة.")
        return redirect("manager_orders")

    if new_status == "in_progress":
        deposit_verified = order.payments.filter(
            payment_type="deposit",
            status="verified"
        ).exists()

        if not deposit_verified:
            messages.error(request, "يجب تأكيد العربون قبل بدء التنفيذ.")
            return redirect("manager_orders")

    order.status = new_status
    order.save(update_fields=["status"])

    messages.success(request, "تم تحديث حالة الطلب بنجاح.")

    return redirect("manager_orders")
@login_required
@require_POST
def upload_order_demo(request, order_id):

    if not request.user.is_superuser:
        if not hasattr(request.user, "profile") or request.user.profile.role != "manager":
            messages.error(request, "غير مسموح لك بتنفيذ هذا الإجراء.")
            return redirect("core:home")

    order = get_object_or_404(Order, id=order_id)

    demo_file = request.FILES.get("demo_file")
    demo_url = request.POST.get("demo_url", "").strip()
    demo_notes = request.POST.get("demo_notes", "").strip()

    if not demo_file and not demo_url:
        messages.error(request, "ارفع ملفًا تجريبيًا أو أضف رابطًا.")
        return redirect("manager_orders")

    if demo_file:
        order.demo_file = demo_file

    order.demo_url = demo_url
    order.demo_notes = demo_notes

    order.save()

    messages.success(request, "تم حفظ الملف التجريبي بنجاح.")
    return redirect("manager_orders")
@login_required
def order_tracking(request, order_id):
    order = get_object_or_404(
        Order.objects.filter(customer=request.user),
        id=order_id
    )

    progress_updates = order.progress_updates.filter(
        is_visible_to_customer=True
    ).select_related("created_by").order_by("-created_at")

    context = {
        "order": order,
        "progress_updates": progress_updates,
    }

    return render(
        request,
        "orders/order_tracking.html",
        context
    )
@login_required
@require_POST
def add_order_progress(request, order_id):

    if not (
        request.user.is_superuser
        or (
            hasattr(request.user, "profile")
            and request.user.profile.role == "manager"
        )
    ):
        messages.error(request, "ليس لديك صلاحية لتنفيذ هذا الإجراء.")
        return redirect("manager_orders")

    order = get_object_or_404(Order, id=order_id)

    title = request.POST.get("title", "").strip()
    description = request.POST.get("description", "").strip()
    progress_value = request.POST.get("progress_percentage", "").strip()

    is_visible = request.POST.get("is_visible_to_customer") == "on"

    if not title:
        messages.error(request, "يرجى كتابة عنوان المرحلة.")
        return redirect("manager_orders")

    try:
        progress_value = int(progress_value)
    except (TypeError, ValueError):
        messages.error(request, "نسبة الإنجاز غير صحيحة.")
        return redirect("manager_orders")

    if not 0 <= progress_value <= 100:
        messages.error(request, "نسبة الإنجاز يجب أن تكون بين 0 و100.")
        return redirect("manager_orders")

    OrderProgressUpdate.objects.create(
        order=order,
        title=title,
        description=description,
        progress_percentage=progress_value,
        is_visible_to_customer=is_visible,
        created_by=request.user,
    )

    order.progress_percentage = progress_value
    order.save(update_fields=["progress_percentage"])

    messages.success(
        request,
        f"تم تحديث تنفيذ الطلب رقم #{order.id} بنجاح."
    )

    return redirect("manager_orders")
