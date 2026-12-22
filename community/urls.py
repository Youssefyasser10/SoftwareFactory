from django.urls import path
from . import views

app_name = "community"

urlpatterns = [
    path("", views.community_home, name="home"),
    path("project/<str:slug>/", views.project_detail, name="project_detail"),
    path("create/", views.create_project, name="create_project"),

    path(
        "project/<int:project_id>/like/",
        views.toggle_like,
        name="toggle_like"
    ),

    path(
        "project/<int:project_id>/comment/",
        views.add_comment,
        name="add_comment"
    ),

    path(
        "comment/<int:comment_id>/edit/",
        views.edit_comment,
        name="edit_comment"
    ),

    path(
        "comment/<int:comment_id>/delete/",
        views.delete_comment,
        name="delete_comment"
    ),
]