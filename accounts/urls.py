
from django.urls import path
from . import views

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
]
