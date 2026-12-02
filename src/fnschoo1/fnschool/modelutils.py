import io
import re
import uuid
from datetime import date, datetime, timedelta
from decimal import (
    ROUND_DOWN,
    ROUND_FLOOR,
    ROUND_HALF_UP,
    Decimal,
    getcontext,
    localcontext,
)
from pathlib import Path

from django.apps import apps
from django.db.models.fields.related import RelatedField
from django.utils.translation import gettext_lazy as _


def get_model_field_names(model):
    field_names = []
    for field in model._meta.get_fields():
        if not field.is_relation:
            field_names.append(field.name)
        else:
            if isinstance(field, RelatedField):
                related_model = field.related_model
                field_names.append(f"{field.name}_id")
                for rel_field in related_model._meta.local_fields:
                    if not rel_field.is_relation:
                        field_names.append(f"{field.name}__{rel_field.name}")

    return field_names


def get_model_fields(model):
    model_fields = [
        {"name": f.name, "verbose_name": _(str(f.verbose_name))}
        for f in model._meta.get_fields()
        if hasattr(f, "verbose_name") and f.verbose_name
    ]
    return model_fields


def _get_all_model_qfields(
    model,
    prefix_verbose_name="",
    prefix_field_name="",
    max_depth=3,
    current_depth=0,
):
    """Recursively collect all fields from model and its FK related models"""
    if current_depth >= max_depth:
        return {}

    _prefix_verbose_name = prefix_verbose_name
    _prefix_field_name = prefix_field_name

    all_fields = {}
    fields = get_model_fields(model)
    for f in fields:
        verbose_name = str(f["verbose_name"])
        field_name = str(f["name"])
        field_name_cp = field_name
        verbose_name = prefix_verbose_name + verbose_name
        field_name = prefix_field_name + field_name
        all_fields[verbose_name] = field_name

        # Check if this field is a ForeignKey
        field = model._meta.get_field(field_name_cp)
        if field.is_relation and field.many_to_one:
            rel_model = field.remote_field.model
            prefix_field_name = field_name + "__"
            prefix_verbose_name = verbose_name + "__"
            rel_fields = _get_all_model_qfields(
                rel_model,
                prefix_verbose_name,
                prefix_field_name,
                max_depth,
                current_depth + 1,
            )
            all_fields.update(rel_fields)
        prefix_verbose_name = _prefix_verbose_name
        prefix_field_name = _prefix_field_name

    return all_fields


def get_all_model_qfields(model, max_depth=4):
    qfields = _get_all_model_qfields(model, max_depth=max_depth)
    qfields = sorted(
        qfields.items(),
        key=lambda kv: len(kv[0]),
        reverse=True,
    )
    return qfields


# The end.
