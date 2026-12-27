import io
import re
from datetime import date, datetime
from decimal import (
    ROUND_DOWN,
    ROUND_FLOOR,
    ROUND_HALF_UP,
    Decimal,
    getcontext,
    localcontext,
)
from pathlib import Path

import numpy as np
import pandas as pd
from dateutil import parser as date_parser
from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.staticfiles.storage import staticfiles_storage
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db.models import (
    DecimalField,
    ExpressionWrapper,
    F,
    IntegerField,
    Q,
    Sum,
    Value,
)
from django.db.models.functions import Coalesce
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import select_template
from django.urls import reverse_lazy
from django.utils.encoding import escape_uri_path
from django.views.decorators.http import require_POST
from fnschool.views import (
    FNCreateView,
    FNDeleteView,
    FNDetailView,
    FNUpdateView,
)

# Create your views here.


def home(request):
    if not request.user.is_authenticated:
        return redirect("fnprofile:login")
    else:
        return redirect("education:list_teacher_leaves")
    return render(request, "fnhome/home.html")


def service_terms(request):
    tpl = select_template(
        [
            "fnhome/site_service_terms.html",
            "fnhome/service_terms.html",
        ]
    )
    return render(request, tpl.origin.name)


# The end.
