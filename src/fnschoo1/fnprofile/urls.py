from django.contrib import admin
from django.urls import include, path

from . import views

app_name = "fnprofile"

urlpatterns = [
    path("logout", views.fnprofile_logout, name="logout"),
    path("new_profile", views.new_fnprofile, name="new_profile"),
    path("login", views.fnprofile_login, name="login"),
    path("update_fnuser", views.update_fnuser, name="update_fnuser"),
    path("emails", views.list_emails, name="list_emails"),
    path("new_email", views.new_email, name="new_email"),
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
