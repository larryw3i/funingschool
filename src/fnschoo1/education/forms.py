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


class StudentProfileUpdateForm(forms.ModelForm):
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

        for field_name in ["enrollment_date"]:
            self.fields[field_name].widget = forms.DateInput(
                attrs={"type": "date"}, format="%Y-%m-%d"
            )
            pass

        for field_name in ["name_i18n", "alias_i18n"]:
            if field_name in self.fields:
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
                pass
            pass
        pass


class TeacherProfileUpdateForm(forms.ModelForm):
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

        for field_name in ["graduation_date", "employment_date"]:
            self.fields[field_name].widget = forms.DateInput(
                attrs={"type": "date"}, format="%Y-%m-%d"
            )
            pass

        for field_name in ["name_i18n", "alias_i18n"]:
            if field_name in self.fields:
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
                pass
            pass
        pass


class CourseCreateForm(forms.ModelForm):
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
        ]
        pass


class CourseUpdateForm(forms.ModelForm):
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
        ]
        pass

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        pass


class TeacherLeaveCreateForm(forms.ModelForm):
    class Meta:
        model = TeacherLeave
        fields = "__all__"
        widgets = {}
        for field_name in ["start_time", "end_time"]:
            widgets.update(
                {
                    field_name: forms.DateTimeInput(
                        attrs={"type": "datetime-local"},
                        format="%Y-%m-%dT%H:%M",
                    )
                }
            )


class TeacherLeaveUpdateForm(forms.ModelForm):
    class Meta:
        model = TeacherLeave
        fields = "__all__"
        widgets = {}
        for field_name in ["start_time", "end_time"]:
            widgets.update(
                {
                    field_name: forms.DateTimeInput(
                        attrs={"type": "datetime-local"},
                        format="%Y-%m-%dT%H:%M",
                    )
                }
            )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in [
            "teacher_profile",
            "status",
        ]:
            self.fields.pop(field_name)
        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})

        today = date.today()
        self.fields["start_time"].initial = today
        self.fields["end_time"].initial = today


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
        for field_name in [
            "established_date",
        ]:
            widgets.update(
                {
                    field_name: forms.DateInput(
                        attrs={"type": "date"},
                        format="%Y-%m-%d",
                    )
                }
            )

        pass

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field_name in [
            "established_date",
        ]:
            widgets.update(
                {
                    field_name: forms.DateInput(
                        attrs={"type": "date"}, format="%Y-%m-%d"
                    )
                }
            )

        for field_name in [
            "name_i18n",
        ]:
            if field_name in self.fields:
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

    def save(self, commit=True):
        instance = super().save(commit=False)
        if instance.superior_organization:
            instance.is_active = False
        if commit:
            instance.save()
        return instance
        pass


class SchoolReviewForm(forms.ModelForm):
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
            self.fields[field_name].widget.attrs.setdefault("class", "")
            if (
                "form-control"
                not in self.fields[field_name].widget.attrs["class"]
            ):
                self.fields[field_name].widget.attrs["class"] += " form-control"

            # Disable all fields except the editable ones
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


class SchoolUpdateForm(forms.ModelForm):
    class Meta:
        model = School
        exclude = [
            "is_active",
            "activation_status_remark",
            "creator",  # Set automatically, should not be changed
            "created_at",  # Auto-set timestamp
            "updated_at",  # Auto-set timestamp
        ]
        widgets = {}
        for field_name in ["established_date", "abolished_date"]:
            widgets.update(
                {
                    field_name: forms.DateTimeInput(
                        attrs={"type": "datetime-local"},
                        format="%Y-%m-%dT%H:%M",
                    )
                }
            )

        widgets.update(
            {
                "description": forms.Textarea(attrs={"rows": 4}),
            }
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def clean_is_active(self):
        """Validate is_active based on superior organization logic."""
        is_active = self.cleaned_data.get("is_active")
        superior = self.cleaned_data.get("superior_organization")

        if superior and is_active:
            raise forms.ValidationError(
                _("Schools with a superior organization must be inactive.")
            )
        return is_active


# The end.
