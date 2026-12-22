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
    path(
    "manager/free-services/",
    views.manager_free_services,
    name="manager_free_services"
),
    path(
    "payment/<int:payment_id>/submit-proof/",
    views.submit_payment_proof,
    name="submit_payment_proof"
),
        path(
        "manager/payments/",
        views.manager_payments,
        name="manager_payments"
    ),

    path(
        "manager/payments/<int:payment_id>/review/",
        views.review_payment,
        name="review_payment"
    ),

    path(
        "payment/<int:payment_id>/retry/",
        views.retry_payment,
        name="retry_payment"
    ),

    path(
        "manager/orders/",
        views.manager_orders,
        name="manager_orders"
    ),

    path(
        "manager/orders/<int:order_id>/update-status/",
        views.update_order_status,
        name="update_order_status"
    ),

    path(
        "manager/orders/<int:order_id>/request-final-payment/",
        views.request_final_payment,
        name="request_final_payment"
    ),
    path(
    "manager/orders/<int:order_id>/upload-demo/",
    views.upload_order_demo,
    name="upload_order_demo"
),
    path(
    "my-orders/<int:order_id>/tracking/",
    views.order_tracking,
    name="order_tracking"
),
    path(
    "manager/orders/<int:order_id>/add-progress/",
    views.add_order_progress,
    name="add_order_progress"
),
]