from urllib.parse import unquote

from django.contrib import messages
from django.db import models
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


class FNUpdateViewMixin:

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["request"] = self.request
        return kwargs

    def get_language_code(self):
        return self.request.LANGUAGE_CODE or "en"

    def get_field_names(self):
        instance = getattr(self, "object", None)
        model = instance._meta.model if instance is not None else self.model
        return [f.name for f in model._meta.fields]

    def _is_i18n_json_field(self, field_name):
        if not field_name.endswith("_i18n"):
            return False
        if field_name not in {f.name for f in self.model._meta.fields}:
            return False
        model_field = self.model._meta.get_field(field_name)
        return isinstance(model_field, models.JSONField)

    def get_initial(self):
        initial = super().get_initial()
        instance = getattr(self, "object", None)
        if instance is None or not instance.pk:
            return initial

        lang = self.get_language_code()
        for field_name in self.get_field_names():
            if not self._is_i18n_json_field(field_name):
                continue
            field_value = getattr(instance, field_name, None)
            if not isinstance(field_value, dict):
                field_value = {}
            initial[field_name] = field_value.get(lang, "") or ""
        return initial


class FNUpdateView(FNUpdateViewMixin, UpdateView):
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        delete_url_prefix = getattr(self, "delete_url_prefix", None)
        if delete_url_prefix:
            context["delete_url"] = reverse_lazy(
                delete_url_prefix, kwargs={"pk": self.object.pk}
            )
        context["form_action_url"] = getattr(
            self, "form_action_url", self.request.get_full_path()
        )
        return context


class FNCreateView(FNUpdateViewMixin, CreateView):
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["form_action_url"] = getattr(
            self, "form_action_url", self.request.get_full_path()
        )
        return context


class FNDetailView(DetailView):
    pass


class FNDeleteView(DeleteView):
    pass


class FNListView(ListView):

    def get_object_action_urls(self, obj):
        return None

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
                    pass
                pass
            pass

        for obj in context["object_list"]:
            obj_actions = self.get_object_action_urls(obj)
            obj.actions = obj_actions
            pass

        return context


def home_view(request):
    return redirect("fnhome:home")


# The end.
