from urllib.parse import urlencode

from django import template
from django.utils.translation import gettext as _

register = template.Library()


@register.simple_tag(takes_context=True)
def auto_format(context, instance, field_name):
    """Format a single field value based on its type."""
    value = getattr(instance, field_name, None)
    if value is None or value == "":
        return ""

    field = instance._meta.get_field(field_name)
    field_type = field.get_internal_type()

    if field_type == "JSONField" and field_name.endswith("_i18n"):
        if not isinstance(value, dict):
            return str(value)
        request = context.get("request")
        lang_code = getattr(request, "LANGUAGE_CODE", "en-us")
        value = value.get(lang_code, value)
        return value

    if field_type == "DateField":
        return value.strftime("%Y/%m/%d")
    if field_type == "DateTimeField":
        return value.strftime("%Y/%m/%d %H:%M")
    if field_type == "BooleanField":
        return _("Yes") if value else _("No")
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
