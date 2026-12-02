from urllib.parse import unquote

from django.http import HttpResponse, QueryDict
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import ListView
from fnschool._models import get_model_field_names


class FNListView(ListView):
    def get_paginate_by(self, queryset):
        return get_page_size_from_cookie(request)

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.select_related("meal_type", "category", "user")
        return queryset

    def paginate_queryset(self, queryset, page_size):
        page_num = get_page_num_from_cookie(request)
        self.kwargs[self.page_kwarg] = page_num
        return super().paginate_queryset(queryset, page_size)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["fields"] = get_model_fields(self.model)
        return context


def home_view(request):
    return redirect("fnhome:home")


# The end.
