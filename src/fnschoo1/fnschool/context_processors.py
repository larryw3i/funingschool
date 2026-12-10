from django.conf import settings as SETTINGS


def settings(request):
    return {
        "DEPLOY_SITE": SETTINGS.DEPLOY_SITE,
        "DEPLOY_LOCAL": SETTINGS.DEPLOY_LOCAL,
        "USER_FULL_NAME": (
            request.user.get_full_name(request)
            if request.user.is_authenticated
            else None
        ),
    }


# The end.
