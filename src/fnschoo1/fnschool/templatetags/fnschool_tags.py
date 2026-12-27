from urllib.parse import urlencode

from django import template
from django.contrib.auth import get_user_model
from django.utils.html import format_html
from django.utils.translation import gettext as _

User = get_user_model()

from education.models import TeacherProfile

register = template.Library()


def is_zh_cn(language_code):
    return language_code in ["zh-cn", "zh-hans", "zh-sg"]


def get_fnuser_name(user, language_code):
    name = None
    first_name, last_name = user.first_name, user.last_name
    if first_name or last_name:
        name = (
            (last_name + first_name)
            if is_zh_cn(language_code)
            else (first_name + " " + last_name)
        )
    else:
        name = user.username

    return name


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
    if field_type == "UUIDField":
        uuid_str = str(value)
        parts = uuid_str.split("-")
        if len(parts) >= 4:
            value = parts[-2]
            return value if field.primary_key else uuid_str
        return uuid_str

    if field.is_relation:
        related_model = field.related_model
        if related_model is User:
            _user = value
            value = _user.get_full_name(request)
            return value

        if related_model is TeacherProfile:
            teacher_profile = value
            value = teacher_profile.get_full_name(request)
            return value

    if field_type in ("ForeignKey", "OneToOneField"):
        return str(value)
    if field_type in ("ImageField", "FileField"):
        if not value:
            return ""
        value = format_html(
            '<a href="{}" target="_blank">{}</a>',
            value.url,
            _("View"),
        )
        return value

    if field.choices:
        display_method = f"get_{field_name}_display"
        if hasattr(instance, display_method):
            return getattr(instance, display_method)()

    return value


# The end.
