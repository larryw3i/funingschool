import logging
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.contrib.sites.shortcuts import get_current_site
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.translation import gettext_lazy as _
from fnschool import _
from fnschool.cookieutils import (
    get_ordering_from_cookie,
    get_search_params_from_cookie,
)
from fnschool.views import FNCreateView, FNDeleteView, FNListView, FNUpdateView

from .fntoken import account_activation_token
from .forms import (
    FnemailCreateForm,
    FnemailDeleteForm,
    FnemailUpdateForm,
    FnuserLoginForm,
    FnuserPasswordUpdateForm,
    FnuserSignupForm,
    FnuserUpdateForm,
)
from .models import Fnemail, Fnuser, resend_verification_email_timedelta

logger = logging.getLogger(__name__)
LOGIN_URL = settings.LOGIN_URL


def get_verification_code_sent_msg(email_address):
    return _(
        "FNSCHOOL has sent a verification email to your email"
        + " address ({email_address}) . Please check it and verify you email."
    ).format(email_address=email_address)


def login(request, user):
    user_login = auth_login(request, user)
    if settings.DEPLOY_SITE:
        user.send_login_notification_email(request)
    return user_login


def delete_fnuser_sessions(user):
    user_sessions = []
    for session in Session.objects.filter(expire_date__gte=timezone.now()):
        session_data = session.get_decoded()
        if session_data.get("_auth_user_id") == str(user.id):
            user_sessions.append(session)
    for session in user_sessions:
        session.delete()
    pass


def fnuser_signup(request):
    if request.user.is_authenticated:
        messages.info(request, _("You are already logged in."))
        return redirect("fnhome:home")

    form = None
    if settings.DEPLOY_SITE and not settings.ALLOW_REGISTRATION:
        return HttpResponse("Not Found", status=404)

    elif request.method == "POST":
        form = FnuserSignupForm(request.POST, request.FILES, request=request)
        if form.is_valid():
            with transaction.atomic():
                user = form.save()
                user.set_password(form.cleaned_data["password1"])
                user.username = form.cleaned_data["username"]
                user.save()
                saved_email = Fnemail.objects.filter(
                    user=user, is_primary=True
                ).first()
                if settings.DEPLOY_SITE and settings.ALLOW_REGISTRATION:
                    if saved_email.send_verification_email(request):
                        messages.success(
                            request,
                            _(
                                "Registration successful! Verification email sent to {email} ."
                            ).format(email=user.email),
                        )
                    else:
                        messages.warning(
                            request,
                            _(
                                "Registration successful, but verification email failed to send."
                            ),
                        )
                    return redirect("fnprofile:edit_email", saved_email.id)
                else:
                    login(request, user)
                    return redirect("fnhome:home")
    else:
        form = FnuserSignupForm(request=request)

    return render(request, "fnprofile/fnuser/new.html", {"form": form})


def fnuser_login(request):
    form = None
    context = {}

    if request.method == "POST":
        form = FnuserLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get("username")
            password = form.cleaned_data.get("password")
            remember_me = form.cleaned_data.get("remember_me")
            if username and password:
                user = (
                    Fnuser.objects.filter(email=username).first()
                    if "@" in username
                    else Fnuser.objects.filter(username=username).first()
                )
                password_is_incorrect_str = _(
                    "The account does not exist or the password is incorrect!"
                )
                password_is_correct = (
                    user.check_password(password) if user else False
                )
                if not user or not password_is_correct:
                    messages.warning(request, password_is_incorrect_str)
                    form.add_error("username", password_is_incorrect_str)
                    pass

                elif settings.DEPLOY_SITE and not user.has_verified_email():
                    saved_email = user.get_first_email()

                    if saved_email:
                        saved_email_id = saved_email.id
                        return redirect("fnprofile:edit_email", saved_email_id)

                    form_email = form.cleaned_data.get("email", "") or None
                    if form_email:
                        saved_email = Fnemail.objects.create(
                            user=user,
                            email=form_email,
                            is_primary=True,
                        )
                        saved_email_id = saved_email.id
                        return redirect("fnprofile:edit_email", saved_email_id)

                    form = FnuserLoginForm(
                        email_required=True,
                        initial={
                            "username": username,
                            "password": password,
                            "remember_me": remember_me,
                        },
                    )
                    form.add_error(
                        "email",
                        _(
                            "Please enter an email address to verify your account!"
                        ),
                    )

                else:
                    login(request, user)
                    if not remember_me:
                        request.session.set_expiry(0)
                    messages.success(
                        request,
                        _("Welcome back, {full_name} !").format(
                            full_name=user.get_full_name(request)
                        ),
                    )
                    next_url = request.POST.get("next") or reverse_lazy(
                        "fnhome:home"
                    )
                    return redirect(next_url)
    else:
        form = FnuserLoginForm(request)

    context.update({"form": form})
    return render(
        request,
        "fnprofile/fnuser/login.html",
        context,
    )


def fnuser_logout(request):
    logout_token = request.GET.get("logout_token", None)
    if logout_token:
        user_id_enc = request.GET.get("user_id", None)
        if not user_id_enc:
            return HttpResponse("Not Found", status=404)
        user_id = force_str(urlsafe_base64_decode(user_id_enc))
        user = get_object_or_404(Fnuser, pk=user_id)
        delete_fnuser_sessions(user)
        messages.info(request, _("You account has been loged out."))
        user.logout_token = None
        user.save(update_fields=["logout_token"])
        return redirect("fnhome:home")

    if request.user.is_authenticated:
        messages.info(request, _("You have been logged out"))
    logout(request)
    return redirect("fnhome:home")


def update_fnuser_password(request):
    reset_password = request.GET.get("reset_password", None)
    if reset_password:
        if request.user.is_authenticated:
            user = request.user
            if not user.send_reset_password_email(request):
                return HttpResponse("Not Found", status=404)
            messages.info(
                request,
                _(
                    "A password reset email has been sent to your email address. "
                    + "Please reset your password according to the instructions "
                    + "in the email."
                ),
            )

            return redirect(
                request.GET.get("next", None)
                or reverse_lazy("fnprofile:update_fnuser")
            )

    reset_password_token = request.GET.get("reset_password_token", None)
    if reset_password_token:
        user_id_enc = request.GET.get("user_id", None)
        user_id = force_str(urlsafe_base64_decode(user_id_enc))
        if not user_id:
            return HttpResponse("Not Found", status=404)
        user = get_object_or_404(Fnuser, pk=user_id)

        if not user.verify_reset_password_token(reset_password_token):
            return HttpResponse("Not Found", status=404)

        logout = request.GET.get("logout", None)
        if logout:
            delete_fnuser_sessions(user)
            pass

        generate_password = request.GET.get("generate", None)
        if generate_password:
            generated_password = make_password(None)
            user.reset_password_token = None
            user.set_password(generated_password)
            user.save()
            messages.success(
                request, _("Your password has been reset automatically.")
            )
            user.send_generate_password_notification_email(
                request, generated_password
            )
            login(request, user)
            return redirect(
                request.GET.get("next", None)
                or reverse_lazy("fnprofile:update_fnuser")
            )
            pass

        enter_password = request.GET.get("enter", None)
        if enter_password:
            if request.method == "GET":
                reset_password_token = user.update_reset_password_token()
                current_site = get_current_site(request)
                update_password_url = (
                    request.scheme
                    + "://"
                    + current_site.domain
                    + reverse("fnprofile:update_fnuser_password")
                    + "?user_id="
                    + user_id_enc
                    + "&reset_password_token="
                    + reset_password_token
                    + "&enter=1"
                )

                form = FnuserPasswordUpdateForm(user)
                return render(
                    request,
                    "fnprofile/fnuser/update_password.html",
                    {
                        "form": form,
                        "user": user,
                        "update_password_url": update_password_url,
                    },
                )

            if request.method == "POST":
                form = FnuserPasswordUpdateForm(user, request.POST)
                if form.is_valid():
                    reset_password_token_is_verified = user.verify_reset_password_token(
                        reset_password_token
                    )
                    if not reset_password_token_is_verified:
                        user.count_reset_password_token_verification_after_failure()
                        return HttpResponse("Not Found", status=404)
                    user.count_reset_password_token_verification_after_success()
                    password = form.cleaned_data["new_password1"]
                    user.reset_password_token = None
                    user.set_password(password)
                    user.save()
                    messages.success(
                        request, _("Your password has been reset.")
                    )
                    login(request, user)
                    return redirect(
                        request.GET.get("next", None)
                        or reverse_lazy("fnprofile:update_fnuser")
                    )

            pass
        pass
    pass


def verify_fnemail(request, pk):
    email_pk = pk
    saved_email = Fnemail.objects.filter(pk=email_pk).first()
    if not saved_email:
        return HttpResponse("Not Found", status=404)

    email_address = saved_email.email
    email_is_verified = saved_email.is_verified
    email_user = saved_email.user

    if not email_user:
        return HttpResponse(
            _("An unknown error has occurred!"),
            content_type="text/plain; charset=utf-8",
        )

    if request.method == "GET":
        token = request.GET.get("verification_token", None)
        if token:
            if saved_email.verification_token_startswith_underline():
                if not saved_email.verify(token):
                    return HttpResponse("Not Found", status=404)
                verification_token = saved_email.update_verification_token(
                    with_underline=False
                )
                verification_url = (
                    request.get_full_path().split("?")[0]
                    + "?verification_token="
                    + verification_token
                )
                return render(
                    request,
                    "fnprofile/fnemail/verify.html",
                    {
                        "verification_url": verification_url,
                        "username": email_user.username,
                        "email": email_address,
                    },
                )

            elif saved_email.verify(token):
                messages.success(request, _("Email verified successfully!"))
                if not request.user.is_authenticated:
                    login(request, email_user)
                return redirect(
                    request.GET.get("next", reverse("fnprofile:list_fnemails"))
                )
            else:
                messages.error(
                    request,
                    _("Token verification failed! Please try again later!"),
                )
            return redirect(reverse_lazy("fnprofile:list_fnemails"))

        resend_verification_email = request.GET.get(
            "resend_verification_email", None
        )
        if resend_verification_email:
            if not saved_email.can_resend_verification_email():
                timedelta_m = (
                    resend_verification_email_timedelta.total_seconds() / 60
                )
                messages.error(
                    request,
                    (
                        _(
                            "Resend verification email failed! Please wait for {timedelta_m} minute and try again."
                        )
                        if timedelta_m == 1
                        else _(
                            "Resend verification email failed! Please wait for {timedelta_m} minutes and try again."
                        )
                    ).format(timedelta_m=timedelta_m),
                )
                return redirect(reverse_lazy("fnprofile:list_fnemails"))

            saved_email.send_verification_email(request)
            messages.success(
                request, get_verification_code_sent_msg(email_address)
            )
            return redirect(reverse_lazy("fnprofile:list_fnemails"))
        pass
    pass


class FnemailListView(LoginRequiredMixin, FNListView):
    model = Fnemail
    template_name = "fnprofile/fnemail/list.html"
    context_object_name = "fnemails"

    new_item_link = {
        "url": reverse_lazy("fnprofile:create_fnemail"),
        "label": _("Add"),
        "target": "fnprofile:create_fnemail",
    }
    sticky_column = "email"

    paginate_by = 10
    paginate_orphans = 2

    def get_object_action_urls(self, obj):
        fnemail = obj
        urls = [
            {
                "url": reverse_lazy(
                    "fnprofile:update_fnemail", kwargs={"pk": fnemail.pk}
                ),
                "label": _("Update"),
                "target": "fnprofile:update_fnemail",
            }
        ]
        if not fnemail.is_verified:
            urls.append(
                {
                    "url": str(
                        reverse_lazy(
                            "fnprofile:verify_fnemail",
                            kwargs={"pk": fnemail.pk},
                        )
                    )
                    + "?resend_verification_email=1",
                    "label": _("Verify"),
                    "target": "fnprofile:list_fnemails",
                }
            )
        return urls

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.filter(Q(user=self.request.user))
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("My Emails")
        return context

    pass


class FnemailCreateView(LoginRequiredMixin, FNCreateView):
    model = Fnemail
    form_class = FnemailCreateForm
    template_name = "fnprofile/fnemail/edit.html"
    success_url = reverse_lazy("fnprofile:list_fnemails")

    def form_valid(self, form):
        form.instance.user = self.request.user
        if form.instance.send_verification_email(self.request):
            messages.success(
                self.request,
                _(
                    "FNSCHOOL has sent a verification email to your email"
                    + " address ({email_address}) . Please check it and verify you email."
                ).format(email_address=form.instance.email),
            )
            pass
        else:
            messages.error(
                self.request,
                _(
                    "FNSCHOOL has sent a verification email to your email"
                    + " address ({email_address}) ."
                ).format(email_address=form.instance.email),
            )
            instance = form.save()
            return redirect(
                reverse_lazy("fnprofile:update_fnemail", pk=instance.pk)
            )

        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Add an email")
        return context


class FnuserUpdateView(LoginRequiredMixin, FNUpdateView):
    model = Fnuser
    form_class = FnuserUpdateForm
    template_name = "fnprofile/fnuser/edit.html"
    success_url = reverse_lazy("fnprofile:update_fnuser")

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset

    def get_object(self, queryset=None):
        return self.request.user

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Update Profile")
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        if form.cleaned_data.get("password"):
            update_session_auth_hash(self.request, self.request.user)
        messages.success(self.request, _("Your profile has been updated."))
        return response


class FnemailUpdateView(LoginRequiredMixin, FNUpdateView):
    model = Fnemail
    form_class = FnemailUpdateForm
    template_name = "fnprofile/fnemail/edit.html"
    success_url = reverse_lazy("fnprofile:list_fnemails")
    delete_url_prefix = "fnprofile:delete_fnemail"

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.filter(user=self.request.user)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Edit Course")
        return context

    def form_valid(self, form):
        obj = form.instance
        want_primary = form.cleaned_data.get("is_primary")
        want_disabled = form.cleaned_data.get("is_disabled")

        with transaction.atomic():
            if want_primary:
                form.instance.is_disabled = False
                Fnemail.objects.filter(
                    user=self.request.user,
                    is_primary=True,
                ).exclude(pk=obj.pk).update(is_primary=False)

            elif want_disabled:
                form.instance.is_primary = False

            response = super().form_valid(form)

            obj.refresh_from_db()
            obj.update_fnuser_email()

            if not want_primary:
                has_primary = Fnemail.objects.filter(
                    user=self.request.user,
                    is_primary=True,
                    is_disabled=False,
                ).exists()

                if not has_primary:
                    available_fnemail = (
                        Fnemail.objects.filter(
                            user=self.request.user,
                            is_disabled=True,
                        )
                        .exclude(pk=obj.pk)
                        .order_by("created_at")
                        .first()
                    )
                    if available_fnemail:
                        available_fnemail.is_disabled = False
                        available_fnemail.is_primary = True
                        available_fnemail.save(
                            update_fields=["is_disabled", "is_primary"]
                        )
                        available_fnemail.update_fnuser_email()
                        pass
                    pass
                pass
            pass

        return response


class FnemailDeleteView(LoginRequiredMixin, FNDeleteView):
    model = Fnemail
    success_url = reverse_lazy("fnprofile:list_fnemails")

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.filter(Q(user=self.request.user))
        return queryset


def get_client_ip(request):
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0]
    return request.META.get("REMOTE_ADDR")


# The end.
