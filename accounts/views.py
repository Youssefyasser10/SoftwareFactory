
from django.shortcuts import render, redirect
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
from core.models import Visitor
from django.contrib.auth.models import User
def get_dashboard_url(user):
    try:
        role = user.profile.role
    except Profile.DoesNotExist:
        role = 'customer'

    dashboards = {
        'manager': 'manager_dashboard',
        'programmer': 'programmer_dashboard',
        'customer': 'customer_dashboard',
    }

    return reverse(dashboards.get(role, 'customer_dashboard'))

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
            return redirect(get_dashboard_url(user))

    return render(request, 'accounts/register.html')

def get_user_role(user):
    try:
        return user.profile.role
    except Profile.DoesNotExist:
        return 'customer'
@require_POST
def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def manager_dashboard(request):
    if get_user_role(request.user) != 'manager':
        return redirect(get_dashboard_url(request.user))

    today = timezone.localdate()
    last_week = timezone.now() - timedelta(days=7)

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
    }

    return render(
        request,
        'accounts/dashboard_manager.html',
        context
    )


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