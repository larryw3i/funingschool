from django.contrib import admin
from django.urls import include, path

from . import views

app_name = "fnprofile"

urlpatterns = [
    path("logout", views.fnuser_logout, name="logout"),
    path("signup", views.fnuser_signup, name="signup"),
    path("login", views.fnuser_login, name="login"),
    path(
        "update_fnuser",
        views.FnuserUpdateView.as_view(),
        name="update_fnuser",
    ),
    path(
        "update_fnuser_password",
        views.update_fnuser_password,
        name="update_fnuser_password",
    ),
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
]
# The end.
