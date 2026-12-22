
from django.urls import path
from . import views
app_name = "accounts"
urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('register/', views.register_customer, name='register'),
    path('logout/', views.logout_view, name='logout'),

    path('dashboard/manager/', views.manager_dashboard, name='manager_dashboard'),
    path('dashboard/programmer/', views.programmer_dashboard, name='programmer_dashboard'),
    path('dashboard/customer/', views.customer_dashboard, name='customer_dashboard'),
    path(
    "dashboard/manager/reply/<int:message_id>/",
    views.reply_to_message,
    name="reply_to_message"
),
path(
    "dashboard/manager/orders/",
    views.manager_orders,
    name="manager_orders"
),

path(
    "dashboard/manager/orders/<int:order_id>/update/",
    views.update_order_status,
    name="update_order_status"
),

path(
    "dashboard/manager/messages/",
    views.manager_messages,
    name="manager_messages"
),
path(
    "settings/",
    views.account_settings,
    name="account_settings"
),
path("setup-manager/", views.setup_manager, name="setup_manager"),
path(
    "dashboard/manager/community/",
    views.manager_community_projects,
    name="manager_community_projects"
),
path(
    "dashboard/manager/community/<int:project_id>/update/",
    views.manager_update_community_project,
    name="manager_update_community_project"
),
]
