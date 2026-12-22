
from django.contrib import admin
from .models import ProgramCategory, ManagementProgram, ProgramFeature


class ProgramFeatureInline(admin.TabularInline):
    model = ProgramFeature
    extra = 1
    fields = (
        "name",
        "description",
        "additional_price_egp",
        "is_optional",
        "is_active",
        "sort_order",
    )


@admin.register(ProgramCategory)
class ProgramCategoryAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "slug",
        "is_active",
        "sort_order",
    )

    list_filter = ("is_active",)
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("sort_order", "name")


@admin.register(ManagementProgram)
class ManagementProgramAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "legacy_code",
        "base_price_egp",
        "is_active",
        "is_featured",
        "sort_order",
    )

    list_filter = (
        "category",
        "is_active",
        "is_featured",
    )

    search_fields = (
        "name",
        "description",
        "legacy_code",
    )

    prepopulated_fields = {"slug": ("name",)}

    inlines = [ProgramFeatureInline]

    ordering = ("category", "sort_order", "name")


@admin.register(ProgramFeature)
class ProgramFeatureAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "program",
        "additional_price_egp",
        "is_optional",
        "is_active",
        "sort_order",
    )

    list_filter = (
        "program__category",
        "program",
        "is_active",
        "is_optional",
    )

    search_fields = (
        "name",
        "description",
        "program__name",
    )

    ordering = ("program", "sort_order", "name")
