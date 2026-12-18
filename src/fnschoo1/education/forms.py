from datetime import date, datetime

from django import forms
from django.db.models import CheckConstraint, Q, Sum
from fnschool import _
from fnschool.forms import FNModelForm

from .models import (
    Course,
    School,
    StudentProfile,
    TeacherLeave,
    TeacherProfile,
    TeacherTraining,
)

current_year = date.today().year
year_range = list(range(current_year - 100, current_year + 1))


class StudentProfileUpdateForm(FNModelForm):
    class Meta:
        model = StudentProfile
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in [
            "user",
        ]:
            self.fields.pop(field_name)
            pass
        pass


class TeacherProfileUpdateForm(FNModelForm):
    class Meta:
        model = TeacherProfile
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in [
            "user",
        ]:
            self.fields.pop(field_name)
            pass
        pass


class CourseCreateForm(FNModelForm):
    class Meta:
        model = Course
        fields = [
            "grade",
            "subject",
            "semester",
            "topic",
            "lesson_plan_file",
            "presentation_file",
            "teaching_material_file",
            "remark",
        ]
        pass


class CourseUpdateForm(FNModelForm):
    class Meta:
        model = Course
        fields = [
            "grade",
            "subject",
            "semester",
            "topic",
            "lesson_plan_file",
            "presentation_file",
            "teaching_material_file",
            "remark",
        ]
        pass

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        pass


class TeacherLeaveCreateForm(FNModelForm):
    class Meta:
        model = TeacherLeave
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in [
            "teacher_profile",
            "status",
        ]:
            self.fields.pop(field_name)

        today = date.today()
        self.fields["start_datetime"].initial = today
        self.fields["end_datetime"].initial = today


class TeacherLeaveUpdateForm(FNModelForm):
    class Meta:
        model = TeacherLeave
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in [
            "teacher_profile",
            "status",
        ]:
            self.fields.pop(field_name)

        today = date.today()
        self.fields["start_datetime"].initial = today
        self.fields["end_datetime"].initial = today


class TeacherLeaveReviewForm(FNModelForm):
    class Meta:
        model = TeacherLeave
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.review_fields = ["status", "remark"]
        for field_name in self.fields:
            if field_name in self.review_fields:
                self.fields[field_name].widget.attrs.update(
                    {"class": "form-control"}
                )
            else:
                self.fields[field_name].disabled = True
                self.fields[field_name].widget.attrs.update(
                    {"class": "form-control", "readonly": True}
                )


class TeacherTrainingForm(FNModelForm):
    class Meta:
        model = TeacherTraining
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop("teacher_profile")


class SchoolCreateForm(FNModelForm):
    class Meta:
        model = School
        fields = [
            "name",
            "name_i18n",
            "established_date",
            "description",
            "emblem",
            "school_motto",
            "learning_motto",
            "superior_organization",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
            "emblem": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "school_motto": forms.TextInput(attrs={"class": "form-control"}),
            "learning_motto": forms.TextInput(attrs={"class": "form-control"}),
        }

        pass

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def save(self, commit=True):
        instance = super().save(commit=False)
        if instance.superior_organization:
            instance.is_active = False
        if commit:
            instance.save()
        return instance
        pass


class SchoolReviewForm(FNModelForm):
    class Meta:
        model = School
        fields = "__all__"

        current_year = date.today().year
        year_range = list(range(current_year - 100, current_year + 1))
        widgets = {}
        for field_name in ["established_date", "abolished_date"]:
            widgets.update(
                {
                    field_name: forms.DateInput(
                        attrs={"type": "date"},
                        format="%Y-%m-%d",
                    )
                }
            )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        editable_fields = ["is_active", "activation_status_remark"]

        for field_name in self.fields:
            if field_name not in editable_fields:
                self.fields[field_name].disabled = True

    def clean_is_active(self):
        is_active = self.cleaned_data.get("is_active")
        activation_status_remark = self.cleaned_data.get(
            "activation_status_remark"
        )

        if not is_active and not activation_status_remark:
            raise forms.ValidationError(
                _(
                    "An activation remark is required when deactivating a school."
                )
            )
        return is_active


class SchoolUpdateForm(FNModelForm):
    class Meta:
        model = School
        exclude = [
            "is_active",
            "activation_status_remark",
            "creator",
            "created_at",
            "updated_at",
        ]
        widgets = {}
        widgets.update(
            {
                "description": forms.Textarea(attrs={"rows": 4}),
            },
        )

    def clean_is_active(self):
        is_active = self.cleaned_data.get("is_active")
        superior = self.cleaned_data.get("superior_organization")

        if superior and is_active:
            raise forms.ValidationError(
                _("Schools with a superior organization must be inactive.")
            )
        return is_active


# The end.
