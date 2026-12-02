from urllib.parse import unquote

from django.http import HttpResponse, QueryDict
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)
from fnschool.cookieutils import (
    get_model_field_names,
    get_object_orders_from_cookie,
    get_page_num_from_cookie,
    get_page_size_from_cookie,
    get_search_params_from_cookie,
)
from fnschool.modelutils import get_model_field_names, get_model_fields


class FNUpdateView(UpdateView):
    pass


class FNDetailView(DetailView):
    pass


class FNDeleteView(DeleteView):
    pass


class FNCreateView(CreateView):
    pass


class FNListView(ListView):
    def get_paginate_by(self, queryset):
        return get_page_size_from_cookie(self.request)

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.select_related("meal_type", "category", "user")
        return queryset

    def paginate_queryset(self, queryset, page_size):
        page_num = get_page_num_from_cookie(self.request)
        self.kwargs[self.page_kwarg] = page_num
        return super().paginate_queryset(queryset, page_size)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["fields"] = get_model_fields(self.model)
        return context


def home_view(request):
    return redirect("fnhome:home")


# The end.
