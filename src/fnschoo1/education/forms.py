from datetime import date, datetime

from django import forms
from django.db.models import CheckConstraint, Q, Sum
from fnschool import _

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


class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in [
            "user",
        ]:
            self.fields.pop(field_name)
        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})


class TeacherProfileForm(forms.ModelForm):
    class Meta:
        model = TeacherProfile
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in [
            "user",
        ]:
            self.fields.pop(field_name)

        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})
        for field_name in ["graduation_date", "employment_date"]:
            self.fields[field_name].widget = forms.SelectDateWidget(
                years=year_range,
                attrs={"style": "width: 33.33%; display: inline-block;"},
            )


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in [
            "teacher_profile",
        ]:
            self.fields.pop(field_name)
        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})


class TeacherLeaveCreateForm(forms.ModelForm):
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
        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})


class TeacherLeaveReviewForm(forms.ModelForm):
    class Meta:
        model = TeacherLeave
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in self.fields:
            if field_name in ["status", "remark"]:
                self.fields[field_name].widget.attrs.update(
                    {"class": "form-control"}
                )
            else:
                self.fields[field_name].disabled = True
                self.fields[field_name].widget.attrs.update(
                    {"class": "form-control", "readonly": True}
                )


class TeacherTrainingForm(forms.ModelForm):
    class Meta:
        model = TeacherTraining
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop("teacher_profile")
        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})


class SchoolCreateForm(forms.ModelForm):
    class Meta:
        model = School
        fields = [
            "name",
            "established_date",
            "description",
            "emblem",
            "school_motto",
            "learning_motto",
            "superior_organization",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "established_date": forms.SelectDateWidget(
                years=year_range,
                attrs={"style": "width: 33.33%; display: inline-block;"},
            ),
            "description": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
            "emblem": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "school_motto": forms.TextInput(attrs={"class": "form-control"}),
            "learning_motto": forms.TextInput(attrs={"class": "form-control"}),
        }
        pass

    def save(self, commit=True):
        instance = super().save(commit=False)
        if instance.superior_organization:
            instance.is_active = False
        if commit:
            instance.save()
        return instance
        pass


# The end.
