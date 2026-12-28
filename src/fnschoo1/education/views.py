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
from urllib.parse import parse_qs, unquote

import numpy as np
import pandas as pd
from dateutil import parser as date_parser
from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db.models import (
    DecimalField,
    ExpressionWrapper,
    F,
    IntegerField,
    Q,
    Sum,
    Value,
)
from django.db.models.functions import Coalesce, TruncMonth
from django.http import HttpResponse, JsonResponse, QueryDict
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils.encoding import escape_uri_path
from django.utils.translation import activate
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST
from fnschool.cookieutils import (
    get_ordering_from_cookie,
    get_search_params_from_cookie,
)
from fnschool.dateutils import parse_date
from fnschool.l10nutils import get_locale
from fnschool.modelutils import get_model_fields
from fnschool.queryutils import QParser
from fnschool.views import (
    FNCreateView,
    FNDeleteView,
    FNDetailView,
    FNListView,
    FNUpdateView,
)

from .forms import (
    CourseCreateForm,
    CourseUpdateForm,
    SchoolCreateForm,
    SchoolUpdateForm,
    StudentProfileUpdateForm,
    TeacherLeaveCreateForm,
    TeacherLeaveReviewForm,
    TeacherLeaveUpdateForm,
    TeacherProfileUpdateForm,
)
from .models import Course, School, StudentProfile, TeacherLeave, TeacherProfile
from .permissions import StudentRequiredMixin, TeacherRequiredMixin

# Create your views here.


class StudentProfileUpdateView(LoginRequiredMixin, FNUpdateView):
    model = StudentProfile
    form_class = StudentProfileUpdateForm
    template_name = "education/student_profile/edit.html"

    def get_object(self, queryset=None):
        if hasattr(self.request.user, "student_profile"):
            object = StudentProfile.objects.get(user=self.request.user)
            return object
        return StudentProfile(user=self.request.user)

    def get_language_code(self):
        return self.request.LANGUAGE_CODE or "en-us"

    def get_initial(self):
        initial = super().get_initial()
        instance = self.get_object()
        if instance.pk:
            lang = self.get_language_code()
            initial["name_i18n"] = (
                instance.name_i18n.get(lang, "") if instance.name_i18n else ""
            )
            initial["alias_i18n"] = (
                instance.alias_i18n.get(lang, "") if instance.alias_i18n else ""
            )
        return initial

    def form_valid(self, form):
        instance = self.get_object()
        saved_fields = {}
        for field_name in ["name_i18n", "alias_i18n"]:
            saved_field = getattr(instance, field_name, {})
            if not isinstance(saved_field, dict):
                saved_field = {}
            saved_fields[field_name] = saved_field

        for field in form.cleaned_data:
            setattr(instance, field, form.cleaned_data[field])

        if not instance.pk:
            instance.user = self.request.user

        lang = self.get_language_code()

        for field_name, saved_field in saved_fields.items():
            saved_field[lang] = form.cleaned_data[field_name]
            setattr(instance, field_name, saved_field)

        instance.save()
        messages.success(self.request, _("Student profile saved successfully."))
        return redirect(self.get_success_url())

    def get_success_url(self):
        next_url = self.request.POST.get("next") or self.request.GET.get("next")
        if next_url:
            return next_url
        return reverse_lazy("education:edit_student_profile")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        instance = self.get_object()
        context.update(
            {
                "user": self.request.user,
                "is_create": not bool(instance.pk),
                "next": self.request.GET.get("next", ""),
            }
        )
        return context


class TeacherProfileUpdateView(LoginRequiredMixin, FNUpdateView):
    model = TeacherProfile
    form_class = TeacherProfileUpdateForm
    template_name = "education/teacher_profile/edit.html"

    def get_object(self, queryset=None):
        queryset = queryset or TeacherProfile.objects
        if hasattr(self.request.user, "teacher_profile"):
            object = queryset.filter(user=self.request.user).first()
            if object:
                return object
        return TeacherProfile(user=self.request.user)

    def form_valid(self, form):
        object = form.save(commit=False)
        object.user = self.request.user
        object.save()
        messages.success(self.request, _("Teacher profile saved successfully."))
        return redirect(self.get_success_url())

    def get_success_url(self):
        next_url = self.request.POST.get("next") or self.request.GET.get("next")
        if next_url:
            return next_url
        return reverse_lazy("education:update_teacher_profile")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        instance = self.get_object()
        is_create = not bool(instance.pk)
        context.update(
            {
                "user": self.request.user,
                "is_create": is_create,
                "next": self.request.GET.get("next", ""),
            }
        )
        context.update(
            {"title": _("Update Profile") if is_create else _("Edit Profile")}
        )
        return context


class TeacherLeaveListView(TeacherRequiredMixin, FNListView):
    model = TeacherLeave
    template_name = "education/teacher_leave/list.html"
    context_object_name = "teacher_leaves"

    new_item_link = {
        "url": reverse_lazy("education:create_teacher_leave"),
        "label": _("Take a leave"),
        "target": "education:create_teacher_leave",
    }
    sticky_column = "teacher_profile"

    paginate_by = 10
    paginate_orphans = 2

    def get_object_action_links(self, obj):
        teacher_leave = obj
        actions = []
        if teacher_leave.approver_profile.user == self.request.user:
            actions.append(
                {
                    "url": reverse_lazy(
                        "education:review_teacher_leave", kwargs={"pk": obj.pk}
                    ),
                    "label": _("Review"),
                    "target": ("education:review_teacher_leave"),
                }
            )
        if teacher_leave.teacher_profile.user == self.request.user:
            actions.append(
                {
                    "url": reverse_lazy(
                        "education:update_teacher_leave", kwargs={"pk": obj.pk}
                    ),
                    "label": _("Edit"),
                    "target": "education:update_teacher_leave",
                }
            )

        return actions

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Teacher Leaves' List")
        return context

    pass


class TeacherLeaveReviewView(TeacherRequiredMixin, FNUpdateView):
    model = TeacherLeave
    form_class = TeacherLeaveReviewForm
    template_name = "education/teacher_leave/edit.html"
    success_url = reverse_lazy("education:list_teacher_leaves")

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.filter(approver_profile__user=self.request.user)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Review Teacher Leave")
        context["submit_label"] = _("Review")
        return context

    def form_valid(self, form):
        instance = TeacherLeave.objects.filter(
            Q(pk=form.instance.pk) & Q(approver_profile__user=self.request.user)
        ).first()
        if instance:
            for field_name in form.review_fields:
                setattr(instance, field_name, form.cleaned_data[field_name])
            instance.save(update_fields=list(form.review_fields))
            messages.success(self.request, _("Teacher leave reviewed."))
        return redirect(self.get_success_url())


class TeacherLeaveUpdateView(TeacherRequiredMixin, FNUpdateView):
    model = TeacherLeave
    form_class = TeacherLeaveUpdateForm
    template_name = "education/teacher_leave/edit.html"
    success_url = reverse_lazy("education:list_teacher_leaves")
    delete_url_prefix = "education:delete_teacher_leave"

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.filter(teacher_profile__user=self.request.user)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Edit Teacher Leave")
        return context


class TeacherLeaveCreateView(TeacherRequiredMixin, FNCreateView):
    model = TeacherLeave
    form_class = TeacherLeaveCreateForm
    template_name = "education/teacher_leave/edit.html"
    success_url = reverse_lazy("education:list_teacher_leaves")

    def form_valid(self, form):
        form.instance.teacher_profile = self.request.user.teacher_profile
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("New Leave Request")
        return context


class TeacherLeaveDeleteView(TeacherRequiredMixin, FNDeleteView):
    model = TeacherLeave
    success_url = reverse_lazy("education:list_teacher_leaves")

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.filter(
            Q(teacher_profile__user=self.request.user)
            | Q(approver__user=self.request.user)
        )
        return queryset


class CourseCreateView(TeacherRequiredMixin, FNCreateView):
    model = Course
    form_class = CourseCreateForm
    template_name = "education/course/edit.html"
    success_url = reverse_lazy("education:list_courses")

    def form_valid(self, form):
        form.instance.teacher_profile = self.request.user.teacher_profile
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Add a Course")
        return context


class CourseUpdateView(TeacherRequiredMixin, FNUpdateView):
    model = Course
    form_class = CourseUpdateForm
    template_name = "education/course/edit.html"
    success_url = reverse_lazy("education:list_courses")
    delete_url_prefix = "education:delete_course"

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.filter(teacher_profile__user=self.request.user)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Edit Course")
        return context


class CourseListView(TeacherRequiredMixin, FNListView):
    model = Course
    template_name = "education/course/list.html"
    context_object_name = "courses"

    new_item_link = {
        "url": reverse_lazy("education:create_course"),
        "label": _("Add"),
        "target": "education:create_course",
    }
    sticky_column = "name"

    paginate_by = 10
    paginate_orphans = 2

    def get_object_action_links(self, obj):
        course = obj
        if not course.teacher_profile.user == self.request.user:
            return None
        urls = [
            {
                "url": reverse_lazy(
                    "education:update_course", kwargs={"pk": course.pk}
                ),
                "label": _("Update"),
                "target": "education:update_course",
            }
        ]
        return urls

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Courses List")
        return context

    pass


class CourseDeleteView(TeacherRequiredMixin, FNDeleteView):
    model = Course
    success_url = reverse_lazy("education:list_courses")

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .filter(teacher_profile__user=self.request.user)
        )


class TeacherListView(TeacherRequiredMixin, FNListView):
    model = TeacherProfile
    template_name = "education/teacher_profile/list.html"
    context_object_name = "teacher_profiles"
    sticky_column = "name"
    paginate_by = 10
    paginate_orphans = 2

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Teachers' List")
        return context


class SchoolCreateView(TeacherRequiredMixin, FNCreateView):
    model = School
    form_class = SchoolCreateForm
    template_name = "education/school/edit.html"
    success_url = reverse_lazy("education:list_schools")

    def form_valid(self, form):
        form.instance.creator = self.request.user.teacher_profile
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Add a School")
        return context


class SchoolListView(TeacherRequiredMixin, StudentRequiredMixin, FNListView):
    model = School
    template_name = "education/school/list.html"
    context_object_name = "schools"

    sticky_column = "name"

    paginate_by = 10
    paginate_orphans = 2

    new_item_link = {
        "url": reverse_lazy("education:create_school"),
        "label": _("Add"),
        "target": "education:create_school",
    }

    def get_object_action_links(self, obj):
        school = obj
        urls = []
        if self.request.user in [u for m, u in school.get_managers()]:
            urls.append(
                {
                    "url": reverse_lazy(
                        "education:update_school", kwargs={"pk": school.pk}
                    ),
                    "label": _("Edit"),
                    "target": "education:update_school",
                }
            )
        return urls

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Schools' List")
        return context


class SchoolUpdateView(TeacherRequiredMixin, FNUpdateView):
    model = School
    form_class = SchoolUpdateForm
    template_name = "education/school/edit.html"
    success_url = reverse_lazy("education:list_schools")
    delete_url_prefix = "education:delete_school"

    def get_object(self, queryset=None):
        queryset = queryset or School.objects
        object = queryset.get(pk=self.kwargs["pk"])
        return object

    def get_queryset(self):
        return super().get_queryset().filter(creator__user=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Edit School")
        return context


class SchoolDeleteView(TeacherRequiredMixin, FNDeleteView):
    model = School
    success_url = reverse_lazy("education:list_schools")

    def get_queryset(self):
        return super().get_queryset().filter(creator__user=self.request.user)


class StudentProfileListView(StudentRequiredMixin, FNListView):
    model = StudentProfile
    template_name = "education/student_profile/list.html"
    context_object_name = "student_profiles"
    sticky_column = "name"
    paginate_by = 10
    paginate_orphans = 2

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Students' List")
        return context


# The end.
