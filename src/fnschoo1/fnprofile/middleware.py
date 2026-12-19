from django.conf import settings
from django.shortcuts import redirect
from django.urls import Resolver404, resolve, reverse


class FNProfileMiddleware:

    EXEMPT_PREFIXES = (
        "/fnprofile/login",
        "/fnprofile/signup",
        "/static/",
        "/media/",
        "/favicon.ico",
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not getattr(settings, "FORCE_LOGIN", False):
            return self.get_response(request)

        if request.user.is_authenticated:
            return self.get_response(request)

        path = request.path_info
        if any(path.startswith(p) for p in self.EXEMPT_PREFIXES):
            return self.get_response(request)

        login_url = reverse("fnprofile:login")
        return redirect(f"{login_url}?next={path}")


# The end.
