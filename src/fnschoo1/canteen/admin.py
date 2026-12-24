# canteen/admin.py
from django.contrib import admin

from .models import CanteenManagerProfile


@admin.register(CanteenManagerProfile)
class CanteenManagerAdmin(admin.ModelAdmin):
    list_display = [
        "user__username",
        "user__phone",
        "user__email",
        "affiliation",
        "superior_department",
        "user__birth_date",
    ]
    search_fields = [
        "user__username",
        "user__first_name",
        "user__last_name",
        "user__email",
        "affiliation",
    ]
    list_filter = ["affiliation"]


# The end.
