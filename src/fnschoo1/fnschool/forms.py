import logging
from urllib.parse import urlencode

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.contrib.sites.shortcuts import get_current_site
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage
from django.db import models, transaction
from django.db.models import Q
from django.forms import ModelForm
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView


class FNModelForm(ModelForm):

    def __init__(self, *args, request=None, **kwargs):
        self.request = request
        super().__init__(*args, **kwargs)

        User = get_user_model()
        print(self.request)
        language_code = getattr(self.request, "LANGUAGE_CODE", "en")
        for field_name, field in self.fields.items():
            field_queryset = getattr(field, "queryset", None)
            if field_name.endswith("_datetime"):
                field.widget = forms.DateTimeInput(
                    attrs={"type": "datetime-local"},
                    format="%Y-%m-%dT%H:%M",
                )
                field.input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S"]
                pass

            elif field_name.endswith("_date"):
                field.widget = forms.DateInput(
                    attrs={"type": "date"}, format="%Y-%m-%d"
                )
                field.input_formats = ["%Y-%m-%d"]
                pass
            elif field_name.endswith("_time"):
                field.widget = forms.TimeInput(
                    attrs={"type": "time"}, format="%H:%M"
                )
                field.input_formats = ["%H:%M", "%H:%M:%S"]
                pass
            elif self._is_i18n_json_field(field_name):
                model_field = self._meta.model._meta.get_field(field_name)
                self.fields[field_name] = forms.CharField(
                    label=model_field.verbose_name,
                    help_text=model_field.help_text,
                    widget=forms.TextInput(
                        attrs={
                            "class": "form-control json-form-control i18n-json-form-control"
                        }
                    ),
                    required=False,
                )
            elif (
                field_name.endswith("_profile")
                and field_queryset
                and isinstance(field, forms.ModelChoiceField)
                and any(
                    [
                        f.name == "user"
                        and f.is_relation
                        and f.related_model is User
                        for f in field_queryset.model._meta.get_fields()
                    ]
                )
            ):
                profile_label = self._get_profile_label(language_code)
                field.label_from_instance = profile_label
            else:
                pass
            pass
        pass

    def _get_profile_label(self, language_code):

        def label(obj):
            name_i18n = getattr(obj, "name_i18n", None)
            profile_school = (
                getattr(obj, "school", None) if hasattr(obj, "school") else None
            )
            name = getattr(obj, "name", None) if hasattr(obj, "name") else None
            if isinstance(name_i18n, dict):
                name_i18n = name_i18n.get(language_code, None)
                if name_i18n:
                    if name:
                        if profile_school:
                            name_i18n = name_i18n + _(
                                "({user_profile_name} {school_name})"
                            ).format(
                                user_profile_name=name,
                                school_name=profile_school.name_i18n
                                or profile_school.name,
                            )
                        else:
                            name_i18n = name_i18n + _(
                                "({user_profile_name})"
                            ).format(user_profile_name=name)
                    return name_i18n

            user = getattr(obj, "user", None)
            is_zh = language_code.startswith("zh")
            if user is None:
                return str(obj)
            first = user.first_name or ""
            last = user.last_name or ""
            if is_zh:
                return f"{last}{first}".strip() or user.username
            return f"{first} {last}".strip() or user.username

        return label

    def _is_i18n_json_field(self, field_name):
        if not field_name.endswith("_i18n"):
            return False
        if (
            getattr(self, "cleaned_data", None)
            and field_name not in self.cleaned_data
        ):
            return False
        _model = self._meta.model
        if field_name not in {f.name for f in _model._meta.fields}:
            return False
        model_field = _model._meta.get_field(field_name)
        if not isinstance(model_field, models.JSONField):
            return False
        return True

    def get_language_code(self):
        request = getattr(self, "request", None)
        if request is not None:
            return request.LANGUAGE_CODE or "en-us"
        from django.utils.translation import get_language

        return get_language() or "en-us"

    def save(self, commit=True):
        instance = super().save(commit=False)
        lang = self.get_language_code()

        for field_name in self.fields:
            if not self._is_i18n_json_field(field_name):
                continue
            value = self.cleaned_data[field_name]
            field_value = None
            if isinstance(value, dict):
                field_value = dict(value)
            else:
                _model = self._meta.model
                saved_field = (
                    _model.objects.filter(pk=instance.pk)
                    .values_list(field_name, flat=True)
                    .first()
                    or {}
                )
                field_value = (
                    saved_field if isinstance(saved_field, dict) else {}
                )
                field_value[lang] = value
            setattr(instance, field_name, field_value)

        if commit:
            instance.save()
            self._save_m2m()
        return instance

    pass


# The end.
