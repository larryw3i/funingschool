import logging
from urllib.parse import urlencode

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.contrib.sites.shortcuts import get_current_site
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage
from django.db import transaction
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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for name, field in self.fields.items():
            if name.endswith("_datetime"):
                field.widget = forms.DateTimeInput(
                    attrs={"type": "datetime-local"},
                    format="%Y-%m-%dT%H:%M",
                )
                field.input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S"]
                pass

            elif name.endswith("_date"):
                field.widget = forms.DateInput(
                    attrs={"type": "date"}, format="%Y-%m-%d"
                )
                field.input_formats = ["%Y-%m-%d"]
                pass
            elif name.endswith("_time"):
                field.widget = forms.TimeInput(
                    attrs={"type": "time"}, format="%H:%M"
                )
                field.input_formats = ["%H:%M", "%H:%M:%S"]
                pass
            elif name.endswith("_i18n"):
                model_field = self._meta.model._meta.get_field(name)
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
            else:
                pass

    pass


# The end.
