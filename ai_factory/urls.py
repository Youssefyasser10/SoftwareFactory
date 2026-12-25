from django.urls import path
from . import views

app_name = "ai_factory"

urlpatterns = [
    path(
        "manager/ai-center/",
        views.ai_development_center,
        name="dashboard"
    ),
    path(
        "manager/ai-center/plan/<int:plan_id>/",
        views.plan_details,
        name="plan_details"
    ),
    path(
        "manager/ai-center/plan/<int:plan_id>/approve/",
        views.approve_plan,
        name="approve_plan"
    ),
    path(
        "manager/ai-center/plan/<int:plan_id>/reject/",
        views.reject_plan,
        name="reject_plan"
    ),
    path(
    "manager/ai-center/plan/<int:plan_id>/start/",
    views.start_build,
    name="start_build",
),

    path(
    "manager/ai-center/build/<int:log_id>/",
    views.build_log_details,
    name="build_log_details",
),
]