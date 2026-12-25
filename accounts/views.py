from django.db.models import Q
from django.shortcuts import render, redirect
from django.shortcuts import render, redirect, get_object_or_404
from django.core.mail import send_mail
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.views.decorators.http import require_POST
from .models import Profile
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.models import User
from orders.models import Order, FreeServiceRequest
from core.models import Visitor, ContactMessage
from django.views.decorators.csrf import ensure_csrf_cookie
from community.models import Project
import logging

logger = logging.getLogger(__name__)
def get_dashboard_url(user):
    try:
        role = user.profile.role
    except Profile.DoesNotExist:
        role = 'customer'

    dashboards = {
        'manager': 'accounts:manager_dashboard',
        'programmer': 'accounts:programmer_dashboard',
        'customer': 'accounts:customer_dashboard',
    }

    return reverse(dashboards.get(role, 'accounts:customer_dashboard'))
@ensure_csrf_cookie
def login_view(request):
    if request.user.is_authenticated:
        return redirect(get_dashboard_url(request.user))

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            request.session.set_expiry(60 * 60 * 24 * 30)
            return redirect(get_dashboard_url(user))

        messages.error(request, 'اسم المستخدم أو كلمة المرور غير صحيحة.')

    return render(request, 'accounts/login.html')


def register_customer(request):
    if request.user.is_authenticated:
        return redirect(get_dashboard_url(request.user))

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not username or not email or not password:
            messages.error(request, 'يرجى ملء جميع البيانات.')
        elif password != confirm_password:
            messages.error(request, 'كلمتا المرور غير متطابقتين.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'اسم المستخدم مستخدم بالفعل.')
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'البريد الإلكتروني مستخدم بالفعل.')
        else:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password
            )

            Profile.objects.create(
                user=user,
                role='customer'
            )

            login(request, user)
            request.session.set_expiry(60 * 60 * 24 * 30)
            return redirect(get_dashboard_url(user))
    orders = Order.objects.select_related("customer").order_by("-created_at")
    programmers = User.objects.filter(profile__role="programmer")
    return render(request, 'accounts/register.html')

def get_user_role(user):
    try:
        return user.profile.role
    except Profile.DoesNotExist:
        return 'customer'
@require_POST
def logout_view(request):
    logout(request)
    return redirect('accounts:login')

@login_required
def manager_dashboard(request):
    if get_user_role(request.user) != 'manager':
        return redirect(get_dashboard_url(request.user))
    orders = Order.objects.select_related("customer").order_by("-created_at")
    programmers = User.objects.filter(profile__role="programmer")
    free_requests = FreeServiceRequest.objects.select_related(
    "customer"
    ).order_by("-created_at")
    contact_messages = ContactMessage.objects.all()
    unread_messages = ContactMessage.objects.filter(is_read=False).count()
    today = timezone.localdate()
    last_week = timezone.now() - timedelta(days=7)
    pending_projects_count = Project.objects.filter(
    status="pending"
        ).count()
    context = {
        'total_visitors': Visitor.objects.count(),

        'today_visitors': Visitor.objects.filter(
            last_seen__date=today
        ).count(),

        'weekly_visitors': Visitor.objects.filter(
            last_seen__gte=last_week
        ).count(),

        'total_customers': User.objects.filter(
            profile__role='customer'
        ).count(),
        "orders": orders,
        "programmers": programmers,
        "free_requests": free_requests,
        "free_status_choices": FreeServiceRequest.STATUS_CHOICES,
        "contact_messages": contact_messages,
        "unread_messages": unread_messages,
        "pending_projects_count": pending_projects_count,
    }
    
    return render(
        request,
        'accounts/dashboard_manager.html',
        context
    )

@login_required
@require_POST
def reply_to_message(request, message_id):
    if get_user_role(request.user) != "manager":
        return redirect(get_dashboard_url(request.user))

    contact_message = get_object_or_404(
        ContactMessage,
        id=message_id
    )

    reply = request.POST.get("reply", "").strip()

    if not reply:
        messages.error(request, "اكتب الرد أولاً.")
        return redirect("accounts:manager_messages")

    contact_message.reply = reply
    contact_message.replied_at = timezone.now()
    contact_message.email_sent = False
    contact_message.save()

    try:
        send_mail(
            subject=f"رد على رسالتك: {contact_message.subject}",
            message=reply,
            from_email=None,
            recipient_list=[contact_message.email],
            fail_silently=False,
        )

        contact_message.email_sent = True
        contact_message.save(update_fields=["email_sent"])

        messages.success(
            request,
            "تم حفظ الرد وإرساله بالبريد الإلكتروني."
        )

    except Exception:
        messages.warning(
            request,
            "تم حفظ الرد داخل الموقع، لكن تعذر إرسال البريد الإلكتروني."
        )

    return redirect("manager_messages")
@login_required
def programmer_dashboard(request):
    if get_user_role(request.user) != 'programmer':
        return redirect(get_dashboard_url(request.user))

    return render(request, 'accounts/dashboard_programmer.html')


@login_required
def customer_dashboard(request):
    if get_user_role(request.user) != 'customer':
        return redirect(get_dashboard_url(request.user))

    return render(request, 'accounts/dashboard_customer.html')
@login_required
def manager_orders(request):
    if get_user_role(request.user) != "manager":
        return redirect(get_dashboard_url(request.user))

    orders = Order.objects.select_related(
        "customer"
    ).order_by("-created_at")

    search_query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()

    if search_query:
        search_filter = Q(program__icontains=search_query) | Q(
            customer__username__icontains=search_query
        )

        if search_query.isdigit():
            search_filter |= Q(id=int(search_query))

        orders = orders.filter(search_filter)

    if status_filter in dict(Order.STATUS_CHOICES):
        orders = orders.filter(status=status_filter)

    context = {
        "orders": orders,
        "search_query": search_query,
        "status_filter": status_filter,
        "status_choices": Order.STATUS_CHOICES,
        "total_orders": Order.objects.count(),
    }

    return render(request, "accounts/manager_orders.html", context)


@login_required
@require_POST
def update_order_status(request, order_id):
    if get_user_role(request.user) != "manager":
        return redirect(get_dashboard_url(request.user))

    order = get_object_or_404(Order, id=order_id)
    new_status = request.POST.get("status", "")

    if new_status not in dict(Order.STATUS_CHOICES):
        messages.error(request, "حالة الطلب غير صحيحة.")
        return redirect("manager_orders")

    order.status = new_status
    order.save(update_fields=["status"])

    messages.success(request, f"تم تحديث حالة الطلب رقم #{order.id}.")

    return redirect("manager_orders")


@login_required
def manager_messages(request):
    if get_user_role(request.user) != "manager":
        return redirect(get_dashboard_url(request.user))

    contact_messages = ContactMessage.objects.all().order_by("-created_at")

    unread_messages = contact_messages.filter(is_read=False).count()

    return render(
        request,
        "accounts/manager_messages.html",
        {
            "contact_messages": contact_messages,
            "unread_messages": unread_messages,
            "total_messages": contact_messages.count(),
        }
    )

@login_required
def account_settings(request):

    profile, created = Profile.objects.get_or_create(
        user=request.user,
        defaults={"role": "customer"}
    )

    if request.method == "POST":

        action = request.POST.get("action")

        if action == "update_profile":

            first_name = request.POST.get("first_name", "").strip()
            last_name = request.POST.get("last_name", "").strip()
            email = request.POST.get("email", "").strip()
            profile_image = request.FILES.get("profile_image")

            if email and User.objects.filter(
                email=email
            ).exclude(id=request.user.id).exists():

                messages.error(request, "هذا البريد الإلكتروني مستخدم بالفعل.")

            else:
                request.user.first_name = first_name
                request.user.last_name = last_name
                request.user.email = email

                request.user.save()

                if profile_image:
                    if profile_image.size > 5 * 1024 * 1024:
                        messages.error(
                            request,
                            "حجم الصورة يجب ألا يتجاوز 5 ميجابايت."
                        )
                        return redirect("accounts:account_settings")

                    profile.profile_image = profile_image
                    profile.save(update_fields=["profile_image"])

                messages.success(request, "تم تحديث بيانات حسابك بنجاح.")

                return redirect("accounts:account_settings")

        elif action == "change_password":

            current_password = request.POST.get("current_password", "")
            new_password = request.POST.get("new_password", "")
            confirm_password = request.POST.get("confirm_password", "")

            if not request.user.check_password(current_password):
                messages.error(request, "كلمة المرور الحالية غير صحيحة.")

            elif len(new_password) < 8:
                messages.error(
                    request,
                    "كلمة المرور الجديدة يجب ألا تقل عن 8 أحرف."
                )

            elif new_password != confirm_password:
                messages.error(request, "كلمتا المرور غير متطابقتين.")

            else:
                request.user.set_password(new_password)
                request.user.save()

                from django.contrib.auth import update_session_auth_hash
                update_session_auth_hash(request, request.user)

                messages.success(request, "تم تغيير كلمة المرور بنجاح.")
                return redirect("accounts:account_settings")

    return render(
        request,
        "accounts/settings.html",
        {
            "profile": profile,
        }
    )
import os
from django.http import HttpResponseForbidden
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
def setup_manager(request):
    if request.method != "POST":
        return HttpResponseForbidden("POST only")

    setup_key = os.environ.get("MANAGER_SETUP_KEY", "")

    if not setup_key or request.POST.get("setup_key") != setup_key:
        return HttpResponseForbidden("Forbidden")

    with transaction.atomic():
        if User.objects.filter(username="youssef2").exists():
            return HttpResponseForbidden("Account already exists")

        password = request.POST.get("password", "")

        try:
            validate_password(password)
        except ValidationError:
            return HttpResponseForbidden("Password does not meet requirements")

        user = User.objects.create_user(
            username="youssef2",
            password=password,
            is_staff=True,
            is_superuser=False,
            is_active=True,
        )

        Profile.objects.create(
            user=user,
            role="manager"
        )

    return HttpResponseForbidden("Manager created successfully")
@login_required
def manager_community_projects(request):
    if get_user_role(request.user) != "manager":
        return redirect(get_dashboard_url(request.user))

    projects = Project.objects.select_related(
        "owner"
    ).order_by("-created_at")

    status_filter = request.GET.get("status", "pending").strip()
    search_query = request.GET.get("q", "").strip()

    if status_filter in dict(Project.STATUS_CHOICES):
        projects = projects.filter(status=status_filter)
    else:
        status_filter = "pending"
        projects = projects.filter(status="pending")

    if search_query:
        projects = projects.filter(
            Q(title__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(owner__username__icontains=search_query)
        )

    context = {
        "projects": projects,
        "status_filter": status_filter,
        "search_query": search_query,
        "status_choices": Project.STATUS_CHOICES,
        "pending_projects_count": Project.objects.filter(
            status="pending"
        ).count(),
        "approved_projects_count": Project.objects.filter(
            status="approved"
        ).count(),
        "rejected_projects_count": Project.objects.filter(
            status="rejected"
        ).count(),
    }

    return render(
        request,
        "accounts/manager_community_projects.html",
        context
    )


@login_required
@require_POST
def manager_update_community_project(request, project_id):
    if get_user_role(request.user) != "manager":
        return redirect(get_dashboard_url(request.user))

    project = get_object_or_404(Project, id=project_id)
    action = request.POST.get("action", "").strip()

    if action == "approve":
        project.status = "approved"
        project.save(update_fields=["status", "updated_at"])
        messages.success(request, "تمت الموافقة على المنشور ونشره بنجاح.")

    elif action == "reject":
        project.status = "rejected"
        project.save(update_fields=["status", "updated_at"])
        messages.success(request, "تم رفض المنشور.")

    else:
        messages.error(request, "الإجراء المطلوب غير صحيح.")

    return redirect("accounts:manager_community_projects")
