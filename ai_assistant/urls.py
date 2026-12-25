from django.urls import path
from . import views

app_name = "ai_assistant"

urlpatterns = [
    path("", views.chat_home, name="chat_home"),

    path(
        "new/",
        views.new_conversation,
        name="new_conversation",
    ),

    path(
        "send/<int:conversation_id>/",
        views.send_chat_message,
        name="send_message",
    ),

    path(
        "delete/<int:conversation_id>/",
        views.delete_conversation,
        name="delete_conversation",
    ),
]