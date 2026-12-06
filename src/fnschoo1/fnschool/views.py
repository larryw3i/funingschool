from urllib.parse import unquote

from django.contrib import messages
from django.http import HttpResponse, QueryDict
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)
from fnschool.cookieutils import (
    get_model_field_names,
    get_ordering_from_cookie,
    get_page_num_from_cookie,
    get_page_size_from_cookie,
    get_search_params_from_cookie,
)
from fnschool.modelutils import get_model_field_names, get_model_fields
from fnschool.queryutils import QParser


class FNUpdateView(UpdateView):
    pass


class FNDetailView(DetailView):
    pass


class FNDeleteView(DeleteView):
    pass


class FNCreateView(CreateView):
    pass


class FNListView(ListView):

    def get_queryset(self):
        queryset = super().get_queryset()
        params = get_search_params_from_cookie(self.request)
        q = params.get("q", "") if params else ""
        if not q:
            return queryset
        q = QParser(self.model).set_value(q).get()
        if q:
            _queryset = queryset
            try:
                queryset = queryset.filter(q)
            except Exception as e:
                queryset = _queryset
                messages.error(
                    self.request, _("Query syntax error: {0}").format(e)
                )
        return queryset

    def get_ordering(self):
        ordering = get_ordering_from_cookie(self.request, self.model)
        return ordering

    def get_paginate_by(self, queryset):
        return get_page_size_from_cookie(self.request)

    def paginate_queryset(self, queryset, page_size):
        page_num = get_page_num_from_cookie(self.request)
        self.kwargs[self.page_kwarg] = page_num
        return super().paginate_queryset(queryset, page_size)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["fields"] = get_model_fields(self.model)
        context["new_item_label"] = _("New {0}").format(
            self.model._meta.verbose_name
        )
        context["ordering"] = self.get_ordering()
        context["update_url_prefix"] = getattr(self, "update_url_prefix", None)
        new_item_url = getattr(self, "new_item_url", None)
        if new_item_url:
            context["new_item_url"] = reverse_lazy(new_item_url)
        sticky_column = getattr(self, "sticky_column", None)

        if sticky_column:
            fields = context.get("fields", [])
            if fields:
                for i, f in enumerate(fields):
                    if f["name"] == sticky_column:
                        context["sticky_index"] = i
                        break
        return context


def home_view(request):
    return redirect("fnhome:home")


# The end.
