from django.conf import settings as SETTINGS


def fnschool_context(request):
    resolver_match = getattr(request, "resolver_match", None)
    app_name = None
    if resolver_match:
        app_name = resolver_match.app_name or resolver_match.namespace or None
    base_template = (
        f"{app_name}/base/document.html" if app_name else "base/document.html"
    )
    navigation_template = (
        f"{app_name}/includes/_navigation.html"
        if app_name
        else "includes/_navigation.html"
    )
    app_main_js_static = (
        f"src/fnschool/{app_name}/main.js" if app_name else None
    )
    user_full_name = (
        request.user.get_full_name(request)
        if request.user.is_authenticated
        else None
    )
    return {
        "DEPLOY_SITE": SETTINGS.DEPLOY_SITE,
        "DEPLOY_LOCAL": SETTINGS.DEPLOY_LOCAL,
        "USER_FULL_NAME": user_full_name,
        "APP_NAME": app_name,
        "BASE_TEMPLATE": base_template,
        "NAVIGATION_TEMPLATE": navigation_template,
        "APP_MAIN_JS_STATIC": app_main_js_static,
        "ALLOW_REGISTRATION": SETTINGS.ALLOW_REGISTRATION,
        "FORCE_LOGIN": SETTINGS.FORCE_LOGIN,
        "SHOW_LICENSE_NAVIGATION": SETTINGS.SHOW_LICENSE_NAVIGATION,
    }


# The end.
