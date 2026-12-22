from django.contrib import admin
from .models import Project, ProjectImage, ProjectLike, ProjectComment


class ProjectImageInline(admin.TabularInline):
    model = ProjectImage
    extra = 1
    fields = ("image", "caption")
    verbose_name = "صورة المشروع"
    verbose_name_plural = "معرض صور المشروع"


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "owner",
        "category",
        "status",
        "views_count",
        "created_at",
    )

    list_filter = (
        "status",
        "category",
        "created_at",
    )

    search_fields = (
        "title",
        "description",
        "owner__username",
        "owner__email",
    )

    readonly_fields = (
        "views_count",
        "created_at",
        "updated_at",
    )

    prepopulated_fields = {
        "slug": ("title",),
    }

    inlines = [ProjectImageInline]

    list_per_page = 25

    actions = ["approve_projects", "reject_projects"]

    @admin.action(description="الموافقة على المشاريع المحددة")
    def approve_projects(self, request, queryset):
        updated = queryset.update(status="approved")
        self.message_user(
            request,
            f"تمت الموافقة على {updated} مشروع."
        )

    @admin.action(description="رفض المشاريع المحددة")
    def reject_projects(self, request, queryset):
        updated = queryset.update(status="rejected")
        self.message_user(
            request,
            f"تم رفض {updated} مشروع."
        )


@admin.register(ProjectComment)
class ProjectCommentAdmin(admin.ModelAdmin):
    list_display = (
        "project",
        "user",
        "is_approved",
        "created_at",
    )

    list_filter = (
        "is_approved",
        "created_at",
    )

    search_fields = (
        "content",
        "user__username",
        "project__title",
    )

    actions = ["approve_comments", "reject_comments"]

    @admin.action(description="الموافقة على التعليقات المحددة")
    def approve_comments(self, request, queryset):
        updated = queryset.update(is_approved=True)
        self.message_user(
            request,
            f"تمت الموافقة على {updated} تعليق."
        )

    @admin.action(description="إخفاء التعليقات المحددة")
    def reject_comments(self, request, queryset):
        updated = queryset.update(is_approved=False)
        self.message_user(
            request,
            f"تم إخفاء {updated} تعليق."
        )


@admin.register(ProjectLike)
class ProjectLikeAdmin(admin.ModelAdmin):
    list_display = (
        "project",
        "user",
        "created_at",
    )

    search_fields = (
        "project__title",
        "user__username",
    )

    list_filter = ("created_at",)