from django.urls import path
from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
    path("my-messages/", views.my_messages, name="my_messages"),

    # User Guide
    path("guide/", views.user_guide, name="user_guide"),
]