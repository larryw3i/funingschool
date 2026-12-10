from urllib.parse import urlencode

from django import template
from django.contrib.auth import get_user_model
from django.utils.translation import gettext as _

User = get_user_model()

from education.models import TeacherProfile

register = template.Library()


def is_zh_hans(language_code):
    return language_code in ["zh-cn", "zh-hans", "zh-sg"]


@register.simple_tag(takes_context=True)
def auto_format(context, instance, field_name):
    value = getattr(instance, field_name, None)
    if value is None or value == "":
        return ""

    field = instance._meta.get_field(field_name)
    field_type = field.get_internal_type()

    request = context.get("request")
    language_code = getattr(request, "LANGUAGE_CODE", "en-us")

    if field_type == "JSONField" and field_name.endswith("_i18n"):
        if not value:
            return ""
        if not isinstance(value, dict):
            return str(value)
        value = value.get(language_code, value)
        return value

    if field_type == "DateField":
        return value.strftime("%Y/%m/%d")
    if field_type == "DateTimeField":
        return value.strftime("%Y/%m/%d %H:%M")
    if field_type == "BooleanField":
        return _("Yes") if value else _("No")

    if field.is_relation:
        related_model = field.related_model
        _user = None
        if related_model is User:
            _user = value
        elif related_model is TeacherProfile:
            _user = value.user

        if not _user:
            return value
        first_name, last_name = _user.first_name, _user.last_name
        if first_name or last_name:
            value = (
                (last_name + first_name)
                if is_zh_hans(language_code)
                else (first_name + " " + last_name)
            )
        else:
            value = _user.username
        return value

    if field_type in ("ForeignKey", "OneToOneField"):
        return str(value)
    if field_type in ("ImageField", "FileField"):
        return (
            f'<a href="{value.url}" target="_blank">{_("View")}</a>'
            if value
            else ""
        )

    if field.choices:
        display_method = f"get_{field_name}_display"
        if hasattr(instance, display_method):
            return getattr(instance, display_method)()

    return value


# The end.
