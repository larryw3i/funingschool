from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from .models import Fnemail, Fnuser

# Register your models here.


class FnuserAdminForm(forms.ModelForm):
    class Meta:
        model = Fnuser
        fields = "__all__"

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip().lower()
        if not email:
            return email

        queryset = Fnemail.objects.filter(email=email, is_verified=True)
        if self.instance and self.instance.pk:
            queryset = queryset.exclude(user=self.instance)
        if queryset.exists():
            raise ValidationError(_("This email has been used by other user."))
        return email


@admin.register(Fnuser)
class FnuserAdmin(admin.ModelAdmin):
    form = FnuserAdminForm
    list_display = ["username", "phone", "birth_date"]
    search_fields = ["username", "phone"]
    list_filter = ["birth_date"]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change and obj.email:
            if not Fnemail.objects.filter(user=obj, email=obj.email).exists():
                Fnemail.objects.create(user=obj, email=obj.email)


# The end.
