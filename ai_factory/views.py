from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db import transaction
from .models import AIProjectPlan, AIBuildLog
from .engine.runner import start_project_build

def manager_required(view_func):
    from functools import wraps

    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        profile = getattr(request.user, "profile", None)

        if not (
            request.user.is_superuser
            or (profile and profile.role == "manager")
        ):
            messages.error(request, "ليس لديك صلاحية الوصول إلى مركز الذكاء الاصطناعي.")
            return redirect("home")

        return view_func(request, *args, **kwargs)

    return wrapper


@manager_required
def ai_development_center(request):
    plans = AIProjectPlan.objects.select_related(
        "customer"
    ).order_by("-created_at")

    context = {
        "plans": plans,
        "pending_count": plans.filter(status="pending").count(),
        "building_count": plans.filter(status="building").count(),
        "review_count": plans.filter(status="review").count(),
        "completed_count": plans.filter(status="completed").count(),
    }

    return render(
        request,
        "ai_factory/dashboard.html",
        context
    )


@manager_required
def plan_details(request, plan_id):
    plan = get_object_or_404(
        AIProjectPlan.objects.select_related("customer"),
        id=plan_id
    )

    build_logs = plan.build_logs.all().order_by("-created_at")

    return render(
        request,
        "ai_factory/plan_details.html",
        {
            "plan": plan,
            "build_logs": build_logs,
            "latest_build": build_logs.first(),
        }
    )


@manager_required
@require_POST
@transaction.atomic
def approve_plan(request, plan_id):
    plan = get_object_or_404(
        AIProjectPlan.objects.select_for_update(),
        id=plan_id
    )

    if plan.status != "pending":
        messages.warning(request, "هذه الخطة ليست في انتظار الموافقة.")
        return redirect(
            "ai_factory:plan_details",
            plan_id=plan.id
        )

    plan.status = "approved"
    plan.save(update_fields=["status", "updated_at"])

    messages.success(
        request,
        "تمت الموافقة على الخطة. لم يبدأ التنفيذ بعد."
    )

    return redirect(
        "ai_factory:plan_details",
        plan_id=plan.id
    )


@manager_required
@require_POST
@transaction.atomic
def reject_plan(request, plan_id):
    plan = get_object_or_404(
        AIProjectPlan.objects.select_for_update(),
        id=plan_id
    )

    if plan.status != "pending":
        messages.warning(request, "لا يمكن رفض هذه الخطة في حالتها الحالية.")
        return redirect(
            "ai_factory:plan_details",
            plan_id=plan.id
        )

    plan.status = "rejected"
    plan.admin_notes = request.POST.get(
        "admin_notes",
        ""
    ).strip()

    plan.save(
        update_fields=[
            "status",
            "admin_notes",
            "updated_at"
        ]
    )

    messages.success(request, "تم رفض الخطة.")

    return redirect(
        "ai_factory:dashboard"
    )
@manager_required
def build_log_details(request, log_id):

    build_log = get_object_or_404(
        AIBuildLog.objects.select_related(
            "project",
            "project__customer",
        ),
        id=log_id,
    )

    return render(
        request,
        "ai_factory/build_log_details.html",
        {
            "build_log": build_log,
        },
    )
@manager_required
@require_POST
@transaction.atomic
def approve_plan(request, plan_id):
    plan = get_object_or_404(
        AIProjectPlan.objects.select_for_update(),
        id=plan_id
    )

    if plan.status != "pending":
        messages.warning(request, "هذه الخطة ليست في انتظار الموافقة.")
    else:
        plan.status = "approved"
        plan.save(update_fields=["status", "updated_at"])
        messages.success(
            request,
            "تمت الموافقة. يمكنك الآن بدء بناء المشروع."
        )

    return redirect("ai_factory:plan_details", plan_id=plan.id)
@manager_required
@require_POST
def start_build(request, plan_id):
    plan = get_object_or_404(AIProjectPlan, id=plan_id)

    try:
        result = start_project_build(plan.id)

        if result.get("status") == "passed":
            messages.success(
                request,
                "تم بناء المشروع بنجاح. يمكنك الآن مراجعة الملفات ونتائج الفحص."
            )
        else:
            messages.warning(
                request,
                "انتهت عملية البناء، لكن المشروع لم يجتز جميع الاختبارات."
            )

    except Exception as error:
        messages.error(
            request,
            f"تعذر تنفيذ البناء: {error}"
        )

    return redirect("ai_factory:plan_details", plan_id=plan.id)
