from django.db import transaction

from .architect import create_build_plan
from .code_generator import generate_project_files
from .workspace import create_workspace, save_project_file
from .reviewer import review_generated_files
from .tester import test_project_files

from ..models import AIBuildLog

from .docker_runner import run_static_checks
def build_project(project_plan):

    if project_plan.status not in ("approved", "building"):
        raise ValueError(
            "يجب موافقة الإدارة على المشروع أولاً."
        )

    log = AIBuildLog.objects.create(
        project=project_plan,
        status="started",
    )

    try:
        project_data = {
            "name": project_plan.project_name,
            "description": project_plan.description,
            "technologies": project_plan.technologies,
            "database": project_plan.database,
            "features": project_plan.features,
            "assumptions": project_plan.assumptions,
        }

        # 1. إعداد خطة البناء
        build_plan = create_build_plan(project_plan)

        log.build_plan = build_plan
        log.save(update_fields=["build_plan", "updated_at"])

        # 2. توليد الملفات
        files = generate_project_files(
            project_data,
            build_plan
        )

        # 3. مراجعة الملفات
        review_generated_files(files)

        # 4. تجهيز مساحة المشروع
        workspace = create_workspace(project_plan.id)

        # 5. التأكد من عدم وجود ملفات سابقة
        for file_data in files:
            target = workspace / file_data["path"]

            if target.exists():
                raise ValueError(
                    f"الملف موجود بالفعل: {file_data['path']}"
                )

        # 6. حفظ الملفات
        generated_files = []

        for file_data in files:
            saved_file = save_project_file(
                project_plan.id,
                file_data["path"],
                file_data["content"]
            )

            generated_files.append(
                str(saved_file.relative_to(workspace))
            )

        log.generated_files = generated_files
        log.status = "generated"
        log.save(
            update_fields=[
                "generated_files",
                "status",
                "updated_at",
            ]
        )

        # 7. الاختبارات
        log.status = "testing"
        log.save(update_fields=["status", "updated_at"])

        test_results = test_project_files(workspace)

        docker_results = run_static_checks(workspace)

        test_results["docker"] = docker_results
        log.test_results = test_results

        if test_results["failed"] > 0 or not docker_results.get("passed"):
            log.status = "failed"
            log.error_message = "المشروع لم يجتز جميع الاختبارات."
        else:
            log.status = "passed"

        log.save(
            update_fields=[
                "test_results",
                "status",
                "error_message",
                "updated_at",
            ]
        )

        return {
            "build_plan": build_plan,
            "generated_files": generated_files,
            "workspace": str(workspace),
            "test_results": test_results,
            "build_log_id": log.id,
            "status": log.status,
        }

    except Exception as error:
        log.status = "failed"
        log.error_message = str(error)
        log.save(
            update_fields=[
                "status",
                "error_message",
                "updated_at",
            ]
        )
        raise
from django.db import transaction

from ..models import AIProjectPlan, AIBuildLog


def start_project_build(plan_id):

    with transaction.atomic():

        plan = AIProjectPlan.objects.select_for_update().get(
            id=plan_id
        )

        if plan.status != "approved":
            raise ValueError(
                "المشروع يجب أن يكون معتمدًا قبل البناء."
            )

        active_build = AIBuildLog.objects.filter(
            project=plan,
            status__in=[
                "started",
                "generated",
                "testing",
            ],
        ).exists()

        if active_build:
            raise ValueError(
                "يوجد بناء نشط لهذا المشروع بالفعل."
            )

        plan.status = "building"
        plan.save(update_fields=["status", "updated_at"])

    try:
        return build_project(plan)

    except Exception:
        plan.refresh_from_db()
        plan.status = "failed"
        plan.save(update_fields=["status", "updated_at"])
        raise