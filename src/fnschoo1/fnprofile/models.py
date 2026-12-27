import os
import re
import sys
import uuid
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import (
    AbstractBaseUser,
    AbstractUser,
    BaseUserManager,
    PermissionsMixin,
    User,
)
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.contrib.sites.shortcuts import get_current_site
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage
from django.db import models, transaction
from django.db.models import Q
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView
from fnschool.cookieutils import get_ordering_from_cookie
from fnschool.l10nutils import get_locale

default_timedelta = timedelta(minutes=5)
resend_verification_email_timedelta = 1 * default_timedelta
temp_id_timedelta = 6 * default_timedelta

temp_id_timedelta = timedelta(minutes=30)
max_email_count = 8
max_username_length = 256
max_email_length = max_username_length
username_validator = UnicodeUsernameValidator()

max_reset_password_token_verification_failed_count = 5
reset_password_token_verification_duration = timedelta(seconds=30)
reset_password_token_verification_unlock_duration = (
    reset_password_token_verification_duration * 5
)

yes_str = _("Yes")
no_str = _("No")


class Gender(models.TextChoices):
    MALE = "M", _("Male")
    FEMALE = "F", _("Female")
    UNKNOWN = "U", "--"


def get_uuid_hex():
    return (
        uuid.uuid4().hex
        + uuid.uuid4().hex
        + uuid.uuid4().hex
        + uuid.uuid4().hex
    )


class Fnuser(AbstractUser):

    groups = models.ManyToManyField(
        "auth.Group",
        verbose_name="groups",
        blank=True,
        help_text=_("The groups this user belongs to."),
        related_name="fn_user_groups",
        related_query_name="fn_user",
    )

    user_permissions = models.ManyToManyField(
        "auth.Permission",
        verbose_name="user permissions",
        blank=True,
        help_text=_("Specific permissions for this user."),
        related_name="fn_user_permissions",
        related_query_name="fn_user",
    )

    username = models.CharField(
        _("User Name"),
        max_length=max_username_length,
        unique=True,
        help_text=_(
            "Required. {0} characters or fewer. Letters, digits and @/./+/-/_ only."
        ).format(max_username_length),
        validators=[username_validator],
        error_messages={
            "unique": _("A user with that username already exists."),
        },
    )
    email = models.EmailField(
        _("Email Address"),
        blank=True,
        null=True,
        unique=True,
        max_length=256,
        help_text=_("Primary email address."),
        error_messages={
            "unique": _("This email is already registered."),
        },
    )

    phone = models.CharField(
        max_length=16,
        blank=True,
        null=True,
        unique=True,
        verbose_name=_("Phone Number"),
    )

    birth_date = models.DateField(
        blank=True, null=True, verbose_name=_("Date of Birth")
    )

    gender = models.CharField(
        max_length=1,
        choices=Gender.choices,
        default=Gender.UNKNOWN,
        verbose_name=_("Gender"),
    )

    avatar = models.ImageField(
        upload_to="avatars/", blank=True, null=True, verbose_name=_("Avatar")
    )

    bio = models.TextField(
        max_length=512, blank=True, verbose_name=_("Biography")
    )

    nationality = models.CharField(
        _("Nationality"),
        max_length=64,
        blank=True,
        null=True,
        help_text=_("Nationality of the user"),
    )

    administrative_level_1 = models.CharField(
        _("Administrative Level 1"),
        max_length=64,
        blank=True,
        null=True,
        help_text=_("Level 1 administrative division (e.g. province)"),
    )
    administrative_level_2 = models.CharField(
        _("Administrative Level 2"),
        max_length=64,
        blank=True,
        null=True,
        help_text=_(
            "Level 2 administrative division (e.g. state / prefecture)"
        ),
    )
    administrative_level_3 = models.CharField(
        _("Administrative Level 3"),
        max_length=64,
        blank=True,
        null=True,
        help_text=_("Level 3 administrative division (e.g. county / city)"),
    )
    administrative_level_4 = models.CharField(
        _("Administrative Level 4"),
        max_length=64,
        blank=True,
        null=True,
        help_text=_("Level 4 administrative division (e.g. township)"),
    )
    administrative_level_5 = models.CharField(
        _("Administrative Level 5"),
        max_length=128,
        blank=True,
        null=True,
        help_text=_("Level 5 administrative division (e.g. village group)"),
    )
    administrative_level_6 = models.CharField(
        _("Administrative Level 6 (Reserved)"),
        max_length=128,
        blank=True,
        null=True,
        help_text=_("Level 6 administrative division (reserved)"),
    )

    household_note = models.TextField(
        _("Household Note"),
        max_length=512,
        blank=True,
        null=True,
        help_text=_("Household registration note"),
    )

    logout_token = models.CharField(
        _("Logout token"),
        max_length=256,
        blank=True,
        null=True,
        help_text=_("Token of logout."),
    )

    reset_password_token = models.CharField(
        _("Reset password token"),
        max_length=256,
        blank=True,
        null=True,
        help_text=_("Token of resetting password."),
    )

    reset_password_token_verification_failed_count = models.PositiveIntegerField(
        _("Reset password token verify failed count"),
        default=0,
        help_text=_(
            "Consecutive failed attempts to verify the reset-password token."
        ),
    )
    reset_password_token_verification_failed_at = models.DateTimeField(
        _("Reset password token verify last failed at"),
        blank=True,
        null=True,
        help_text=_(
            "When the last failed reset-password token verification happened."
        ),
    )

    created_at = models.DateTimeField(
        null=True, auto_now_add=True, verbose_name=_("Time of creating.")
    )

    updated_at = models.DateTimeField(
        null=True, auto_now=True, verbose_name=_("Time of updating.")
    )

    class Meta:
        verbose_name = _("user information")
        verbose_name_plural = _("user information")

    def __str__(self):
        return _("{0}'s information").format(self.username)

    def get_full_name(self, request=None):
        full_name = None
        if not self.first_name and not self.last_name:
            full_name = self.username
            return full_name

        if request:
            local = get_locale(request=request)
            if local.is_zh_hans:
                full_name = "{0}{1}".format(self.last_name, self.first_name)
                return full_name

        full_name = "{0} {1}".format(self.first_name, self.last_name)
        return full_name

    def get_primary_email(self):
        primary_email = self.emails.get(is_primary=True, is_disabled=False)
        return primary_email.email

    def has_verified_email(self):
        if not self.emails.exists():
            return False
        return self.emails.filter(is_verified=True, is_disabled=False).exists()

    def get_first_email(self):
        return self.emails.first()

    def get_enabled_emails(self):
        emails = self.emails.filter(is_verified=True, is_disabled=False).all()
        return emails

    def get_verified_emails(self):
        emails = self.emails.filter(is_verified=True).all()
        return emails

    def generate_logout_token(self):
        logout_token = get_uuid_hex()
        self.logout_token = make_password(logout_token)
        self.save(update_fields=["logout_token"])

        return logout_token

    def send_login_notification_email(self, request):
        logout_token = self.generate_logout_token()
        reset_password_token = self.update_reset_password_token()
        current_site = get_current_site(request)
        user_id = urlsafe_base64_encode(force_bytes(self.pk))
        logout_url = (
            request.scheme
            + "://"
            + current_site.domain
            + reverse("fnprofile:logout")
            + "?user_id="
            + user_id
            + "&logout_token="
            + logout_token
        )

        update_password_url = (
            request.scheme
            + "://"
            + current_site.domain
            + reverse("fnprofile:update_fnuser_password")
            + "?user_id="
            + user_id
            + "&reset_password_token="
            + reset_password_token
        )
        generate_password_url = update_password_url + "&generate=1"
        update_password_url += "&enter=1"

        login_ip = (
            request.META.get("REMOTE_ADDR", None)
            or request.META.get("HTTP_X_FORWARDED_FOR", None)
            or _("Unknown")
        )
        HTTP_USER_AGENT = request.META.get("HTTP_USER_AGENT", _("Unknown"))
        mail_subject = _("You have logged in to FNSCHOOL .")
        message = render_to_string(
            "fnprofile/fnemail/login_notification_email.html",
            {
                "USER_FULL_NAME": self.get_full_name(request),
                "HTTP_USER_AGENT": HTTP_USER_AGENT,
                "login_ip": login_ip,
                "logout_url": logout_url,
                "update_password_url": update_password_url,
                "generate_password_url": generate_password_url,
            },
        )
        to_emails = [e.email for e in self.get_enabled_emails()]
        email = EmailMessage(
            mail_subject,
            message,
            from_email=settings.EMAIL_HOST_USER,
            to=to_emails,
        )
        email.send()
        return True

    def verify_logout_token(self, logout_token=None):
        if not logout_token:
            return False
        if not check_password(logout_token, self.logout_token):
            return False
        self.logout_token = None
        self.save(update_fields=["logout_token"])
        return True

    def update_reset_password_token(self):
        reset_password_token = get_uuid_hex()
        self.reset_password_token = make_password(reset_password_token)
        self.save(update_fields=["reset_password_token"])

        return reset_password_token

    def send_reset_password_email(self, request):
        reset_password_token = self.update_reset_password_token()
        current_site = get_current_site(request)
        user_id = urlsafe_base64_encode(force_bytes(self.pk))
        update_password_url = (
            request.scheme
            + "://"
            + current_site.domain
            + reverse("fnprofile:update_fnuser_password")
            + "?user_id="
            + user_id
            + "&reset_password_token="
            + reset_password_token
            + "&enter=1"
        )
        mail_subject = _("Reset your FNSCHOOL login password.")
        message = render_to_string(
            "fnprofile/fnemail/update_password_email.html",
            {
                "USER_FULL_NAME": self.get_full_name(request),
                "update_password_url": update_password_url,
            },
        )
        to_emails = [e.email for e in self.get_enabled_emails()]
        email = EmailMessage(
            mail_subject,
            message,
            from_email=settings.EMAIL_HOST_USER,
            to=to_emails,
        )
        email.send()
        return True

    def reset_password_token_verification_is_locked(self):
        if (
            self.reset_password_token_verification_failed_count
            < max_reset_password_token_verification_failed_count
        ):
            return False
        if not self.reset_password_token_verification_failed_at:
            return False
        lock_until = (
            self.reset_password_token_verification_failed_at
            + reset_password_token_verification_duration
        )

        unlock_until = (
            self.reset_password_token_verification_failed_at
            + reset_password_token_verification_unlock_duration
        )
        if timezone.now() > unlock_until:
            self.clear_reset_password_token_verification_failure()
            return False

        return timezone.now() < lock_until

    def record_reset_password_token_verification_failure(self):
        self.reset_password_token_verification_failed_count += 1
        self.reset_password_token_verification_failed_at = timezone.now()
        self.save(
            update_fields=[
                "reset_password_token_verification_failed_count",
                "reset_password_token_verification_failed_at",
            ]
        )

    def clear_reset_password_token_verification_failure(self):
        if (
            self.reset_password_token_verification_failed_count == 0
            and self.reset_password_token_verification_failed_at is None
        ):
            return
        self.reset_password_token_verification_failed_count = 0
        self.reset_password_token_verification_failed_at = None
        self.save(
            update_fields=[
                "reset_password_token_verification_failed_count",
                "reset_password_token_verification_failed_at",
            ]
        )

    def send_new_password_notification_email(self, request, new_password):
        mail_subject = _("Your password has been regenerated.")
        message = render_to_string(
            "fnprofile/fnemail/new_password_notification_email.html",
            {
                "USER_FULL_NAME": self.get_full_name(request),
                "new_password": new_password,
            },
        )
        to_emails = [e.email for e in self.get_enabled_emails()]
        email = EmailMessage(
            mail_subject,
            message,
            from_email=settings.EMAIL_HOST_USER,
            to=to_emails,
        )
        email.send()
        return True

    def verify_reset_password_token(self, reset_password_token=None):
        msg = None
        if self.reset_password_token_verification_is_locked():
            return ("TooManyRequests", False)
        if not reset_password_token:
            return ("Failed", False)
        if not check_password(reset_password_token, self.reset_password_token):
            return ("Failed", False)
        return msg, True

    def clean(self):
        if self.email == "":
            self.email = None


class Fnemail(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_("ID"),
    )
    user = models.ForeignKey(
        Fnuser,
        on_delete=models.CASCADE,
        related_name="emails",
        verbose_name=_("User"),
        db_index=True,
    )

    email = models.EmailField(
        _("Email address"),
        max_length=max_email_length,
        db_index=True,
        help_text=_("Please enter a valid email address"),
    )
    is_verified = models.BooleanField(
        _("Is verified"),
        default=False,
        help_text=_("Whether the email has been verified"),
    )

    verification_token = models.CharField(
        _("Verification token"),
        max_length=256,
        blank=True,
        null=True,
        help_text=_("Token for email verification"),
    )

    verification_token_updated_at = models.DateTimeField(
        _("Verification email sent at"),
        blank=True,
        null=True,
        help_text=_("When the verification email was last sent"),
    )

    remark = models.TextField(
        _("Remark"),
        blank=True,
        null=True,
        help_text=_("Additional remarks or notes of email"),
    )

    is_disabled = models.BooleanField(
        _("is disabled"),
        default=False,
        help_text=_("Whether this email address is disabled"),
    )

    is_primary = models.BooleanField(
        _("Is primary"),
        default=False,
        help_text=_("Whether this is the primary email address"),
    )

    verified_at = models.DateTimeField(
        _("Verified at"),
        blank=True,
        null=True,
        help_text=_("When the email was verified"),
    )

    created_at = models.DateTimeField(
        _("Created at"),
        auto_now_add=True,
        db_index=True,
    )

    updated_at = models.DateTimeField(
        _("Updated at"),
        auto_now=True,
    )

    @property
    def verified_at_t(self):
        return self.verified_at if self.verified_at else _("Unverified")

    @property
    def is_verified_t(self):
        return yes_str if self.is_verified else no_str

    @property
    def is_disabled_t(self):
        return yes_str if self.is_disabled else no_str

    @property
    def is_primary_t(self):
        return yes_str if self.is_primary else no_str

    class Meta:
        verbose_name = _("User Email")
        verbose_name_plural = _("User Emails")
        ordering = ["-is_primary", "-is_verified", "-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["email"],
                condition=models.Q(is_verified=True),
                name="unique_verified_email",
                violation_error_message=_(
                    "This email has been used by other user."
                ),
            ),
            models.UniqueConstraint(
                fields=["user"],
                condition=models.Q(is_primary=True, is_disabled=False),
                name="unique_user_primary_email",
                violation_error_message=_(
                    "You can only have one primary email."
                ),
            ),
        ]

        indexes = [
            models.Index(fields=["user", "is_primary", "is_disabled"]),
            models.Index(fields=["email", "is_verified"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"{self.user.username}: {self.email}"

    def can_resend_verification_email(self):
        if not self.verification_token_updated_at:
            return True
        time_since_last = (
            timezone.now() - self.verification_token_updated_at
        ).total_seconds()
        return (
            time_since_last
            >= resend_verification_email_timedelta.total_seconds()
        )

    def update_verification_token(self, with_underline=False):
        verification_token = get_uuid_hex()
        self.verification_token = make_password(verification_token)
        if with_underline:
            self.verification_token = "__" + self.verification_token
        self.verification_token_updated_at = timezone.now()
        self.save(
            update_fields=[
                "verification_token",
                "verification_token_updated_at",
            ]
        )

        return verification_token

    def verification_token_startswith_underline(self):
        return self.verification_token.startswith("__")

    def send_verification_email(self, request):
        if not self.can_resend_verification_email():
            return False
        token = self.update_verification_token(with_underline=True)
        current_site = get_current_site(request)
        email_pk = self.pk
        verification_url = (
            request.scheme
            + "://"
            + current_site.domain
            + reverse("fnprofile:verify_fnemail", kwargs={"pk": email_pk})
            + "?verification_token="
            + token
        )
        mail_subject = _("Activate your account.")
        message = render_to_string(
            "fnprofile/fnemail/verification_email.html",
            {
                "USER_FULL_NAME": self.user.get_full_name(request),
                "verification_url": verification_url,
            },
        )
        to_email = self.email
        email = EmailMessage(
            mail_subject,
            message,
            from_email=settings.EMAIL_HOST_USER,
            to=[to_email],
        )
        email.send()
        return True

    def clean(self):
        super().clean()
        self.email = self.email.lower().strip()
        if not re.match(
            r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", self.email
        ):
            raise ValidationError({"email": _("Invalid email format.")})

    def update_fnuser_email(self, messages=None):
        if not (self.is_primary and self.is_verified and not self.is_disabled):
            return False

        if self.user.email == self.email:
            return False

        self.user.email = self.email
        self.user.save(update_fields=["email"])
        return True

    def verify(self, token):
        if self.verification_token_updated_at:
            expiry_time = (
                self.verification_token_updated_at
                + resend_verification_email_timedelta
            )
            if timezone.now() > expiry_time:
                return False

        if not self.verification_token:
            return False

        verification_token_startswith_underline = (
            self.verification_token_startswith_underline()
        )
        verification_token = (
            self.verification_token[2:]
            if verification_token_startswith_underline
            else self.verification_token
        )
        if not check_password(token, verification_token):
            return False

        if not verification_token_startswith_underline:
            self.is_verified = True

        self.verified_at = timezone.now()
        self.verification_token = None
        self.save(
            update_fields=["is_verified", "verified_at", "verification_token"]
        )

        Fnuser.objects.filter(email=self.email).exclude(pk=self.user_id).update(
            email=None
        )

        Fnemail.objects.filter(
            Q(is_verified=False) & Q(email=self.email) & ~Q(user=self.user)
        ).delete()

        if not Fnemail.objects.filter(
            user=self.user, is_primary=True, is_verified=True
        ).exists():
            self.is_primary = True
            self.save(update_fields=["is_primary"])

        self.update_fnuser_email()

        return True

    def set_as_primary(self):
        if not self.is_verified:
            raise ValidationError(
                {
                    "email": _(
                        "Email must be verified before setting as primary."
                    )
                }
            )

        if self.is_disabled:
            raise ValidationError(
                {"email": _("Email must be active to set as primary.")}
            )

        Fnemail.objects.filter(user=self.user, is_primary=True).update(
            is_primary=False
        )
        self.is_primary = True
        self.save(update_fields=["is_primary"])
        self.update_fnuser_email()
        return True

    @property
    def status_display(self):
        if self.is_disabled:
            return _("Disabled")
        elif not self.is_verified:
            return _("Unverified")
        elif self.is_primary:
            return _("Primary")
        else:
            return _("Verified")

    @property
    def status_color(self):
        if self.is_disabled:
            return "secondary"
        elif not self.is_verified:
            return "warning"
        elif self.is_primary:
            return "success"
        else:
            return "info"


# The end.
