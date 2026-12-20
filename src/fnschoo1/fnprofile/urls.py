from django.contrib import admin
from django.urls import include, path

from . import views

app_name = "fnprofile"

urlpatterns = [
    path("logout", views.fnuser_logout, name="logout"),
    path("signup", views.fnuser_signup, name="signup"),
    path("login", views.fnuser_login, name="login"),
    path("update_fnuser", views.update_fnuser, name="update_fnuser"),
    path("emails", views.list_emails, name="list_emails"),
    path("new_email", views.new_email, name="new_email"),
    path(
        "create_fnemail",
        views.FnemailCreateView.as_view(),
        name="create_fnemail",
    ),
    path(
        "update_fnemail/<uuid:pk>",
        views.FnemailUpdateView.as_view(),
        name="update_fnemail",
    ),
    path(
        "list_fnemails", views.FnemailListView.as_view(), name="list_fnemails"
    ),
    path(
        "delete_fnemail/<uuid:pk>",
        views.FnemailDeleteView.as_view(),
        name="delete_fnemail",
    ),
    path(
        "verify_fnemail/<uuid:pk>",
        views.verify_fnemail,
        name="verify_fnemail",
    ),
    path("view_email/<uuid:email_id>", views.view_email, name="view_email"),
    path(
        "edit_email/<uuid:email_id>",
        views.edit_email,
        name="edit_email",
    ),
    path(
        "delete_email/<uuid:email_id>", views.delete_email, name="delete_email"
    ),
]
# The end.
