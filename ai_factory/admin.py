from django.contrib import admin

from .models import AIProjectPlan, AIBuildLog


@admin.register(AIProjectPlan)
class AIProjectPlanAdmin(admin.ModelAdmin):

    list_display = (
        "project_name",
        "customer",
        "estimated_complexity",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "estimated_complexity",
        "created_at",
    )

    search_fields = (
        "project_name",
        "customer__username",
        "original_request",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)


@admin.register(AIBuildLog)
class AIBuildLogAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "project",
        "status",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "project__project_name",
        "project__customer__username",
        "error_message",
    )

    readonly_fields = (
        "project",
        "status",
        "generated_files",
        "test_results",
        "build_plan",
        "error_message",
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False