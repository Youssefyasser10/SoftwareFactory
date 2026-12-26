

from django.urls import path
from . import views

urlpatterns = [
    path("", views.configurator, name="configurator"),
    path("review/", views.review_order, name="review_order"),
    path("confirm/", views.confirm_order, name="confirm_order"),
    path("payment/", views.payment_methods, name="payment_methods"),
    path(
    "database-diagnostic/",
    views.database_diagnostic,
    name="database_diagnostic",
),
]
