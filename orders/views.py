from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required

from .models import Order, FreeServiceRequest
from django.views.decorators.http import require_POST



@login_required
def select_payment(request):

    if request.method != "POST":
        return redirect("configurator")

    payment_method = request.POST.get("payment_method")

    allowed_methods = ["vodafone_cash", "orange_cash"]

    if payment_method not in allowed_methods:
        messages.error(request, "من فضلك اختر طريقة دفع صحيحة.")
        return redirect("payment_methods")

    order_id = request.session.get("current_order_id")

    if not order_id:
        messages.error(request, "لم يتم العثور على الطلب.")
        return redirect("configurator")

    order = get_object_or_404(
        Order,
        id=order_id,
        customer=request.user
    )

    order.payment_method = payment_method
    order.save(update_fields=["payment_method"])

    return render(request, "orders/payment_instructions.html", {
        "order": order,
        "payment_method": payment_method,
    })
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

    # التأكد أن المستخدم مدير
    try:
        if request.user.profile.role != "manager":
            messages.error(request, "غير مسموح لك بتنفيذ هذا الإجراء.")
            return redirect("customer_dashboard")
    except Exception:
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
        return redirect("manager_dashboard")

    service_request.status = new_status
    service_request.save(update_fields=["status"])

    messages.success(request, "تم تحديث حالة طلب الخدمة بنجاح.")

    return redirect("manager_dashboard")
@login_required
@require_POST
def deliver_free_service(request, request_id):

    # التأكد من أن المستخدم مدير
    try:
        if request.user.profile.role != "manager":
            messages.error(request, "غير مسموح لك بتنفيذ هذا الإجراء.")
            return redirect("customer_dashboard")
    except Exception:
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

    return redirect("manager_dashboard")
@login_required
def deliver_free_service_page(request, request_id):

    if request.user.profile.role != "manager":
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