from django.contrib import admin

from .models import Fnemail, Fnuser

# Register your models here.


@admin.register(Fnuser)
class FnuserAdmin(admin.ModelAdmin):
    list_display = [
        "username",
        "phone",
        "birth_date",
    ]
    search_fields = ["username", "phone"]
    list_filter = ["birth_date"]

    def user(self, obj):
        if obj:
            return obj.username
        return "No User"


@admin.register(Fnemail)
class FnuserAdmin(admin.ModelAdmin):
    list_display = [
        "user__username",
        "email",
        "is_verified",
    ]
    search_fields = [
        "email",
    ]
    list_filter = ["email"]


# The end.
