import re
from urllib.parse import unquote

from django.http import HttpResponse, QueryDict
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext_lazy as _
from fnschool.modelutils import get_model_field_names


def get_ordering_from_cookie(request, model=None, name=None):
    params = get_search_params_from_cookie(request, name)
    field_names = get_model_field_names(model) if model else None

    ordering = []
    ordering_param = params.get("ordering", "")
    if ordering_param:
        ordering_param = ordering_param.replace("%2B", "+")
        field_orders = re.findall(r"[+-][^+-]+", ordering_param)
        for field_order in field_orders:
            field_name = field_order[1:]
            if not field_name in field_names:
                continue
            if field_order.startswith("+"):
                ordering.append(field_name)
            elif field_order.startswith("-"):
                ordering.append(field_order)

    ordering = ordering if ordering else ["-updated_at"]
    return ordering
    pass


def get_page_size_from_cookie(request, name=None):
    max_page_size = 100
    default_page_size = 10
    params = get_search_params_from_cookie(request, name)
    _page_size = params.get("page_size", str(default_page_size))

    if not _page_size.isdigit() or int(_page_size) < 1:
        return default_page_size

    return min(int(_page_size), max_page_size)


def get_page_num_from_cookie(request, name=None):
    params = get_search_params_from_cookie(request, name)
    page_num = params.get("page_num", 1)
    return page_num


def get_search_params_from_cookie(request, name=None):
    name = name or request.path
    if name.endswith("/"):
        name = name.rstrip("/")
    if name.startswith("/"):
        name = name.lstrip("/")
    if name in request.COOKIES:
        params = unquote(request.COOKIES[name])
        if params.startswith("?"):
            params = params[1:]
        params = QueryDict(params)
        return params
    return QueryDict()


# The end.
