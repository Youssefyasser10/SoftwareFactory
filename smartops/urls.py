from django.urls import path
from . import views

app_name = "smartops"

urlpatterns = [
    # Dashboard
    path("", views.dashboard, name="dashboard"),

    # Guide
    path("guide/", views.guide, name="guide"),

    # Modules
    path("modules/", views.modules_list, name="modules"),
    path("modules/create/", views.module_create, name="module_create"),
    path("modules/<int:module_id>/", views.module_detail, name="module_detail"),

    # Tables
    path("modules/<int:module_id>/tables/", views.module_tables, name="module_tables"),
    path("modules/<int:module_id>/tables/create/", views.table_create, name="table_create"),
    path("modules/<int:module_id>/tables/<int:table_id>/", views.table_detail, name="table_detail"),

    # Fields
    path("modules/<int:module_id>/tables/<int:table_id>/fields/create/", views.field_create, name="field_create"),
    path("modules/<int:module_id>/tables/<int:table_id>/fields/<int:field_id>/edit/", views.field_edit, name="field_edit"),
    path("modules/<int:module_id>/tables/<int:table_id>/fields/<int:field_id>/delete/", views.field_delete, name="field_delete"),

    # Records
    path("modules/<int:module_id>/tables/<int:table_id>/records/create/", views.record_create, name="record_create"),
    path("modules/<int:module_id>/tables/<int:table_id>/records/<int:record_id>/edit/", views.record_edit, name="record_edit"),
    path("modules/<int:module_id>/tables/<int:table_id>/records/<int:record_id>/delete/", views.record_delete, name="record_delete"),

    # Module Actions
    path("modules/<int:module_id>/delete/", views.module_delete, name="module_delete"),
    path("modules/<int:module_id>/toggle/", views.module_toggle, name="module_toggle"),

    # Automations
    path("automation/", views.automation_list, name="automation"),
    path("automation/create/", views.automation_create, name="automation_create"),
    path("automation/<int:automation_id>/edit/", views.automation_edit, name="automation_edit"),
    path("automation/<int:automation_id>/toggle/", views.automation_toggle, name="automation_toggle"),
    path("automation/<int:automation_id>/delete/", views.automation_delete, name="automation_delete"),
    path("automation/<int:automation_id>/logs/", views.automation_logs, name="automation_logs"),

    # Other Pages - Temporary
    # =====================================================
# Reports Builder
# =====================================================

path(
    "reports/",
    views.reports,
    name="reports",
),

path(
    "reports/create/",
    views.report_create,
    name="report_create",
),

path(
    "reports/<int:report_id>/",
    views.report_detail,
    name="report_detail",
),

path(
    "reports/<int:report_id>/delete/",
    views.report_delete,
    name="report_delete",
),

path(
    "reports/<int:report_id>/toggle/",
    views.report_toggle,
    name="report_toggle",
),
    # =====================================================
    # SmartOps Users & Permissions
    # =====================================================

    path(
        "users/",
        views.users_list,
        name="users",
    ),

    path(
        "users/modules/<int:module_id>/add/",
        views.member_add,
        name="member_add",
    ),

    path(
        "users/members/<int:member_id>/edit/",
        views.member_edit,
        name="member_edit",
    ),

    path(
        "users/members/<int:member_id>/toggle/",
        views.member_toggle,
        name="member_toggle",
    ),

    path(
        "users/members/<int:member_id>/delete/",
        views.member_delete,
        name="member_delete",
    ),
    path("settings/", views.workspace_settings, name="settings"),
    path("plans/", views.plans, name="plans"),
    # =====================================================
    # Dashboard Builder
    # =====================================================

    path(
        "dashboards/",
        views.dashboard_builder,
        name="dashboard_builder",
    ),

    path(
        "dashboards/create/",
        views.dashboard_create,
        name="dashboard_create",
    ),

    path(
        "dashboards/<int:dashboard_id>/",
        views.dashboard_detail,
        name="dashboard_detail",
    ),

    path(
        "dashboards/<int:dashboard_id>/delete/",
        views.dashboard_delete,
        name="dashboard_delete",
    ),

    path(
        "dashboards/<int:dashboard_id>/toggle/",
        views.dashboard_toggle,
        name="dashboard_toggle",
    ),
    path(
    "dashboards/<int:dashboard_id>/widgets/create/",
    views.dashboard_widget_create,
    name="dashboard_widget_create",
),
path(
    "dashboards/<int:dashboard_id>/widgets/<int:widget_id>/edit/",
    views.dashboard_widget_edit,
    name="dashboard_widget_edit",
),

path(
    "dashboards/<int:dashboard_id>/widgets/<int:widget_id>/delete/",
    views.dashboard_widget_delete,
    name="dashboard_widget_delete",
),

path(
    "dashboards/<int:dashboard_id>/widgets/<int:widget_id>/move/",
    views.dashboard_widget_move,
    name="dashboard_widget_move",
),
]