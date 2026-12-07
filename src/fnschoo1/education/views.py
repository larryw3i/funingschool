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
from fnschool.local import get_local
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
    TeacherProfileUpdateForm,
)
from .models import Course, School, StudentProfile, TeacherLeave, TeacherProfile
from .permissions import StudentRequiredMixin, TeacherRequiredMixin

# Create your views here.


@login_required
def edit_teacher_profile(request):
    if hasattr(request.user, "teacher_profile"):
        instance = request.user.teacher_profile
    else:
        instance = None

    language_code = request.LANGUAGE_CODE or "en-us"

    if request.method == "POST":
        saved_fields = {}
        for field_name in ["name", "alias"]:
            saved_fields[field_name] = getattr(instance, field_name, None)
        form = TeacherProfileUpdateForm(request.POST, instance=instance)
        next_url = request.POST.get("next")

        if form.is_valid():
            teacher_profile = form.save(commit=False)
            if not instance:
                teacher_profile.user = request.user
            for field_name, field_value in saved_fields.items():
                if not isinstance(field_value, dict):
                    field_value = {}
                field_value[language_code] = form.cleaned_data[field_name]
                setattr(teacher_profile, field_name, field_value)

            teacher_profile.save()
            messages.success(request, _("Teacher profile saved successfully."))

            if next_url:
                return redirect(next_url)
            return redirect("education:edit_teacher_profile")
    else:
        initial = {}
        if instance:
            initial["name"] = (
                instance.name.get(language_code, "") if instance.name else ""
            )
            initial["alias"] = (
                instance.alias.get(language_code, "") if instance.alias else ""
            )
        form = TeacherProfileUpdateForm(instance=instance, initial=initial)
        next_url = request.GET.get("next", "")

    return render(
        request,
        "education/teacher_profile/edit.html",
        {
            "form": form,
            "user": request.user,
            "is_create": instance is None,
            "next": next_url,
        },
    )


@login_required
def edit_student_profile(request):
    if hasattr(request.user, "student_profile"):
        instance = request.user.student_profile
    else:
        instance = None

    if request.method == "POST":
        form = StudentProfileUpdateForm(request.POST, instance=instance)
        next_url = request.POST.get("next")

        if form.is_valid():
            student_profile = form.save(commit=False)
            if not instance:
                student_profile.user = request.user
            student_profile.save()
            messages.success(request, _("Student profile saved successfully."))

            if next_url:
                return redirect(next_url)
            return redirect("education:list_students")
    else:
        form = StudentProfileUpdateForm(instance=instance)
        next_url = request.GET.get("next", "")

    return render(
        request,
        "education/student_profile/edit.html",
        {
            "form": form,
            "user": request.user,
            "is_create": instance is None,
            "next": next_url,
        },
    )


class TeacherLeaveListView(TeacherRequiredMixin, FNListView):
    model = TeacherLeave
    template_name = "education/teacher_leave/list.html"
    context_object_name = "teacher_leaves"

    new_item_url = "education:create_teacher_leave"
    update_url_prefix = "education:update_teacher_leave"
    sticky_column = "name"

    paginate_by = 10
    paginate_orphans = 2

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.filter(teacher_profile__user=self.request.user)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Teacher Leaves' List")
        return context

    pass


class TeacherLeaveUpdateView(TeacherRequiredMixin, FNUpdateView):
    model = TeacherLeave
    form_class = SchoolUpdateForm
    template_name = "education/teacher_leave/edit.html"
    success_url = reverse_lazy("education:list_teacher_leaves")

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.filter(teacher_profile__user=self.request.user)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Edit Teacher Leave")
        context["delete_url"] = reverse_lazy(
            "education:delete_teacher_leave", kwargs={"pk": self.object.pk}
        )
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
        context["title"] = _("Request Leave")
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
    form_class = SchoolUpdateForm
    template_name = "education/course/edit.html"
    success_url = reverse_lazy("education:list_courses")

    def get_queryset(self):
        # Only allow editing schools created by current user
        return super().get_queryset().filter(creator__user=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Edit Course")
        context["delete_url"] = reverse_lazy(
            "education:delete_course", kwargs={"pk": self.object.pk}
        )
        return context


class CourseListView(TeacherRequiredMixin, FNListView):
    model = Course
    template_name = "education/course/list.html"
    context_object_name = "courses"

    new_item_url = "education:create_course"
    update_url_prefix = "education:update_course"
    sticky_column = "name"

    paginate_by = 10
    paginate_orphans = 2

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.filter(teacher_profile__user=self.request.user)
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

    new_item_url = "education:create_school"
    update_url_prefix = "education:update_school"
    sticky_column = "name"

    paginate_by = 10
    paginate_orphans = 2

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.filter(creator__user=self.request.user)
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

    def get_queryset(self):
        # Only allow editing schools created by current user
        return super().get_queryset().filter(creator__user=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = _("Edit School")
        context["delete_url"] = reverse_lazy(
            "education:delete_school", kwargs={"pk": self.object.pk}
        )
        return context


class SchoolDeleteView(TeacherRequiredMixin, FNDeleteView):
    model = School
    success_url = reverse_lazy("education:list_schools")

    def get_queryset(self):
        return super().get_queryset().filter(creator__user=self.request.user)


class StudentListView(StudentRequiredMixin, FNListView):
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


# The end.
