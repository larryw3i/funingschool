from django.conf import settings as SETTINGS


def settings(request):
    resolver_match = getattr(request, "resolver_match", None)
    app_name = None
    if resolver_match:
        app_name = resolver_match.app_name or resolver_match.namespace or ""
    return {
        "DEPLOY_SITE": SETTINGS.DEPLOY_SITE,
        "DEPLOY_LOCAL": SETTINGS.DEPLOY_LOCAL,
        "USER_FULL_NAME": (
            request.user.get_full_name(request)
            if request.user.is_authenticated
            else None
        ),
        "APP_NAME": app_name,
    }


# The end.
