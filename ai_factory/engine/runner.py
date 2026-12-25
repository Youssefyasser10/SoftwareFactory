from django.db import transaction

from ..models import AIProjectPlan, AIBuildLog
from .builder import build_project


def start_project_build(plan_id):

    with transaction.atomic():
        plan = AIProjectPlan.objects.select_for_update().get(
            id=plan_id
        )

        allowed_statuses = ["approved", "failed"]

        if plan.status not in allowed_statuses:
            raise ValueError(
                "يجب أن تكون الخطة موافقًا عليها أو أن يكون البناء السابق قد فشل."
            )

        active_build = AIBuildLog.objects.filter(
            project=plan,
            status__in=["started", "generated", "testing"],
        ).exists()

        if active_build:
            raise ValueError("يوجد بناء نشط بالفعل.")

        plan.status = "building"
        plan.save(update_fields=["status", "updated_at"])

    try:
        result = build_project(plan)

        plan.refresh_from_db()

        plan.status = (
            "review"
            if result.get("status") == "passed"
            else "failed"
        )

        plan.save(update_fields=["status", "updated_at"])

        return result

    except Exception:
        plan.refresh_from_db()
        plan.status = "failed"
        plan.save(update_fields=["status", "updated_at"])
        raise