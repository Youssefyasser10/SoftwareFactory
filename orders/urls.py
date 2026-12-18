from django.urls import path
from . import views

urlpatterns = [
    path(
        "select-payment/",
        views.select_payment,
        name="select_payment"
    ),

    path(
        "free-services/",
        views.free_services,
        name="free_services"
    ),

    path(
        "free-services/<int:request_id>/update/",
        views.update_free_service_status,
        name="update_free_service_status"
    ),

    path(
        "free-services/<int:request_id>/deliver/",
        views.deliver_free_service,
        name="deliver_free_service"
    ),
    path(
    "free-services/<int:request_id>/deliver-page/",
    views.deliver_free_service_page,
    name="deliver_free_service_page"
    ),
    path(
    "my-deliveries/",
    views.customer_free_deliveries,
    name="customer_free_deliveries"
),
    path("my-orders/", views.customer_orders, name="customer_orders"),
]