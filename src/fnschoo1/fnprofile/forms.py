import os
import re
import sys
from datetime import date

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import (
    AuthenticationForm,
    SetPasswordForm,
    UserCreationForm,
)
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.contrib.sites.shortcuts import get_current_site
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage
from django.core.validators import validate_email
from django.forms import ModelForm
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView
from fnschool.forms import FNModelForm
from fnschool.l10nutils import get_locale

from .fntoken import account_activation_token
from .models import Fnemail, Fnuser, max_email_count, max_username_length

min_username_length = 2


class FnuserLoginForm(AuthenticationForm):

    username = forms.CharField(
        label=_("User Name or Email Address"),
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": _("Please enter user name or email address."),
                "autocomplete": "username",
                "autofocus": True,
            }
        ),
        max_length=max_username_length,
        error_messages={
            "required": _("Please enter user name or email address."),
            "max_length": _("The content you entered is too long."),
        },
    )

    remember_me = forms.BooleanField(
        label=_("Remeber me?"),
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    def __init__(self, request, *args, **kwargs):
        self.request = request
        self.email_required = kwargs.pop("email_required", False)
        super().__init__(request, *args, **kwargs)

        if self.email_required:
            email_field = forms.EmailField(
                label=_("Email Address"),
                required=True,
                widget=forms.EmailInput(
                    attrs={
                        "class": "form-control",
                        "placeholder": _("example@domain.com"),
                        "autocomplete": "email",
                    }
                ),
                max_length=max_username_length,
                help_text=_("We'll send a verification email to this address."),
            )
            self.fields.update({"email": email_field})
            pass

        password_field = self.fields["password"]
        password_field.widget.attrs.update(
            {
                "placeholder": _("Please enter password."),
                "autocomplete": "current-password",
            }
        )

    def clean_username(self):
        username = self.cleaned_data.get("username", "").strip()
        if not username:
            raise ValidationError(
                _("Please enter your user name or email address.")
            )

        if len(username) < min_username_length:
            raise ValidationError(
                _(
                    "The username must be at least {min_length} characters long."
                ).format(min_length=min_username_length)
            )

        if len(username) > max_username_length:
            raise ValidationError(
                _(
                    "The username can be up to {max_length} characters only."
                ).format(max_length=max_username_length)
            )
        return username

    def clean_password(self):
        password = self.cleaned_data.get("password", "")
        if not password:
            raise ValidationError(_("Please enter the password."))
        return password

    def clean_email(self):
        email = self.cleaned_data.get("email")
        email = email.lower().strip()
        try:
            if email:
                validate_email(email)
        except ValidationError:
            raise ValidationError(_("Please enter a valid email address."))

        return email

    def clean(self):
        cleaned_data = super().clean()
        return cleaned_data


class FnuserSignupForm(UserCreationForm):
    agree_terms = forms.BooleanField(
        label=_("I agree to the Terms of Service above."),
        widget=forms.CheckboxInput(
            attrs={
                "class": "form-check-input",
            }
        ),
        required=True,
        error_messages={
            "required": _("You must agree to the Terms of Service above.")
        },
    )

    generate_password = forms.BooleanField(
        label=_("Automatically generate a password for me."),
        initial=True,
        widget=forms.CheckboxInput(
            attrs={
                "class": "form-check-input",
            }
        ),
    )

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request")
        super().__init__(*args, **kwargs)

        email_field = self.fields.get("email")
        if email_field:
            email_field.label = (
                _("Email Address (Required)")
                if settings.DEPLOY_SITE
                else _("Email Address (Optional)")
            )
            email_field.required = settings.DEPLOY_SITE
            email_field.help_text = _(
                "We'll send a verification email to this address."
            )
            email_field.widget.attrs.update(
                {"placeholder": _("Please enter an email address.")}
            )

        username_field = self.fields.get("username")
        username_field.widget.attrs.update(
            {"placeholder": _("Please enter a user name.")}
        )

        generated_password = make_password(None)
        password_field = self.fields.get("password1")
        password_field.widget.attrs.update(
            {"data-generated_password": generated_password}
        )

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email", "") or None

        if settings.DEPLOY_SITE and not email:
            raise self.add_error("email", _("Please enter email."))
        elif email:
            try:
                validate_email(email)
            except ValidationError:
                raise self.add_error(
                    "email", _("Please enter a valid email address.")
                )
        elif Fnemail.objects.filter(email=email, is_verified=True).exists():
            self.add_error("email", _("A user with that email already exists."))
        else:
            pass

        return cleaned_data

    class Meta:
        model = Fnuser
        fields = (
            "username",
            "email",
            "generate_password",
            "password1",
            "password2",
            "agree_terms",
        )

    def clean_username(self):
        from .models import max_email_length, max_username_length

        username = self.cleaned_data.get("username")
        if not username:
            raise ValidationError(_("Please enter a username."))
        username_regex = r"^[\w.@+-]+\Z"
        if not re.match(username_regex, username):
            raise ValidationError(
                _(
                    "Username can only contain letters, digits and @/./+/-/_ characters."
                )
            )

        if len(username) < min_username_length:
            raise ValidationError(
                _("Username must be at least {min_length} characters.").format(
                    min_length=min_username_length
                )
            )

        if len(username) > max_username_length:
            raise ValidationError(
                _("Username cannot exceed {max_length} characters.").format(
                    max_length=max_username_length
                )
            )

        if Fnuser.objects.filter(username=username).exists():
            raise ValidationError(_("This username is already taken."))
        return username.strip()

    def clean_email(self):
        email = self.cleaned_data.get("email")

        if not email:
            if settings.DEPLOY_LOCAL:
                return email
            raise ValidationError(_("Please enter an email address."))

        try:
            validate_email(email)
        except ValidationError:
            raise ValidationError(_("Please enter a valid email address."))

        email = email.lower().strip()
        if Fnemail.objects.filter(email=email, is_disabled=False).exists():
            raise ValidationError(_("This email is already registered."))

        return email

    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get("username")
        email = cleaned_data.get("email")

        if username and email and username.lower() in email.lower():
            self.add_error(
                "username",
                _("Username should not be part of your email address."),
            )

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        email_address = self.cleaned_data["email"]
        if email_address:
            user.email = self.cleaned_data["email"]

        if commit:
            user.save()
            if email_address:
                fn_email = Fnemail.objects.create(
                    user=user, email=user.email, is_primary=True
                )

        return user


class FnuserUpdateForm(FNModelForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.request = kwargs.pop("request")
        self.locale = get_locale(request=self.request)

        self.fields["username"] = forms.CharField(
            max_length=128,
            label=_("User Name"),
            widget=forms.TextInput(attrs={"placeholder": _("User Name")}),
        )

        if not settings.DEPLOY_SITE:
            self.fields["password"] = forms.CharField(
                label=_("Password"),
                widget=forms.PasswordInput(
                    attrs={"placeholder": _("Password")}
                ),
                required=False,
            )
            self.fields["password_confirm"] = forms.CharField(
                label=_("Confirm Password"),
                required=False,
                widget=forms.PasswordInput(
                    attrs={"placeholder": _("Confirm Password")}
                ),
            )

        self.fields["avatar"].widget.attrs.update(
            {"class": "form-control-file"}
        )
        ordered_field_names = [
            "avatar",
            "username",
            *(
                ("last_name", "first_name")
                if self.locale.is_zh_hans
                else ("first_name", "last_name")
            ),
            "phone",
            "birth_date",
            "gender",
        ]

        household_address_field_names = [
            "nationality",
            "administrative_level_1",
            "administrative_level_2",
            "administrative_level_3",
            "administrative_level_4",
            "administrative_level_5",
            "administrative_level_6",
        ]
        if self.locale.is_zh_hans:
            household_address_field_names = household_address_field_names[::-1]
        household_address_field_names.append("household_note")

        ordered_field_names += household_address_field_names

        ordered_field_names += [
            "bio",
            "birth_date",
        ]

        if not settings.DEPLOY_SITE:
            ordered_field_names += ["password", "password_confirm"]

        self.fields = {
            name: self.fields.get(name) for name in ordered_field_names
        }

    class Meta:
        current_year = date.today().year
        model = Fnuser
        fields = "__all__"

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")

        if password or password_confirm:
            if password != password_confirm:
                self.add_error("password_confirm", _("Passwords do not match."))

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data.get("password")
        if password:
            user.set_password(password)
        if commit:
            user.save()
        return user


class FnuserPasswordUpdateForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


class FnemailCreateForm(forms.ModelForm):
    class Meta:
        model = Fnemail
        fields = ["email", "remark"]

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)
        super().__init__(*args, **kwargs)
        email_field = self.fields["email"]
        remark_field = self.fields["remark"]
        email_field.widget.attrs.update(
            {
                "autocomplete": "email",
                "placeholder": _("name@example.domain"),
            }
        )
        email_field.label = _("Email Address")
        email_field.help_text = _("Add a new email address to your account.")

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if not email:
            raise ValidationError(_("Please enter an email address."))
        try:
            validate_email(email)
        except ValidationError:
            raise ValidationError(_("Please enter a valid email address."))

        email = email.lower().strip()
        if Fnemail.objects.filter(user=self.request.user, email=email).exists():
            raise ValidationError(_("You have already added this email."))

        other_user = Fnemail.objects.filter(
            email=email, is_verified=True
        ).first()
        if other_user and other_user != self.request.user:
            raise ValidationError(
                _("This email is already used by another user.")
            )

        return email


class FnemailUpdateForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request")
        super().__init__(*args, **kwargs)

        self.fields["email"].widget.attrs["readonly"] = "readonly"
        self.fields["is_verified"].widget.attrs["onclick"] = "return false;"
        if not self.instance.is_verified:
            self.fields["is_disabled"].widget.attrs["onclick"] = "return false;"
            self.fields["is_primary"].widget.attrs["onclick"] = "return false;"
        if self.instance.is_primary:
            self.fields["is_disabled"].widget.attrs["onclick"] = "return false;"
        if (
            self.request.user.is_authenticated
            and len(self.request.user.get_enabled_emails()) == 1
            and self.instance.is_primary == True
        ):
            self.fields["is_primary"].widget.attrs["onclick"] = "return false;"

    class Meta:
        model = Fnemail
        fields = ["email", "is_verified", "is_disabled", "is_primary"]
        widgets = {
            "is_primary": forms.CheckboxInput(
                attrs={
                    "class": "form-check-input",
                }
            ),
        }
        labels = {
            "is_primary": _("Set as primary email"),
        }
        help_texts = {
            "is_primary": _("Primary email will be used for notifications."),
        }


class FnemailDeleteForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].widget.attrs["readonly"] = "readonly"

    class Meta:
        model = Fnemail
        fields = ["email", "is_verified", "is_disabled", "is_primary"]


# The end.
