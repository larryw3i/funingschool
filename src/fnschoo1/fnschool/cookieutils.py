from urllib.parse import unquote

from django.http import HttpResponse, QueryDict
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext_lazy as _
from fnschool.modelutils import get_model_field_names


def get_page_size_from_cookie(request, name=None):
    max_page_size = 100
    page_size = 10
    params = get_search_params_from_cookie(request, name)
    _page_size = params.get("page_size", page_size)
    if not _page_size.isdigit() or int(_page_size) < 1:
        page_size = min(_page_size, max_page_size)

    return page_size


def get_page_num_from_cookie(request, name=None):
    params = get_search_params_from_cookie(request, name)
    page_num = params.get("page_num", 1)
    return page_num


def get_search_params_from_cookie(request, name=None):
    params = QueryDict()
    name = name or request.path
    if name.endswith("/"):
        name = name.rstrip("/")
    if name.startswith("/"):
        name = name.lstrip("/")
    if name in request.COOKIES:
        params = unquote(request.COOKIES[name])
        if params.startswith("?"):
            params = consumptions_sort_params[1:]
        params = QueryDict(params)
        return params
    return QueryDict()


def get_object_orders_from_cookie(request, name=None, model=None):
    name = name or request.path
    orders = []
    params = get_search_params_from_cookie(request, name)
    field_names = get_model_field_names(model) if model else None

    if params:
        for key, value in params.items():
            if key.startswith("sort_"):
                key = key[5:]
                if not field_names or key in field_names:
                    orders.append(f"-{key}" if value == "-" else key)
    orders.reverse()
    return orders or []


def home_view(request):
    return redirect("fnhome:home")


# The end.
