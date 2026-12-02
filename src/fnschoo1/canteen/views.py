import io
import re
import uuid
from datetime import date, datetime, timedelta
from decimal import (
    ROUND_DOWN,
    ROUND_FLOOR,
    ROUND_HALF_UP,
    Decimal,
    getcontext,
    localcontext,
)
from pathlib import Path
from urllib.parse import parse_qs, unquote

import numpy as np
import pandas as pd
from canteen.permissions import CanteenManagerRequiredMixin
from dateutil import parser as date_parser
from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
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
from django.db.models.functions import Coalesce, TruncMonth
from django.http import HttpResponse, JsonResponse, QueryDict
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils.encoding import escape_uri_path
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST
from fnschool.cookieutils import (
    get_object_orders_from_cookie,
    get_search_params_from_cookie,
)
from fnschool.dateutils import parse_date
from fnschool.local import get_local
from fnschool.modelutils import get_model_fields
from fnschool.views import (
    FNCreateView,
    FNDeleteView,
    FNDetailView,
    FNListView,
    FNUpdateView,
)
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

from .decorators import canteen_manager_required
from .forms import (
    CanteenManagerProfileForm,
    CategoryForm,
    ConsumptionForm,
    IngredientForm,
    MealTypeForm,
    PurchasedIngredientsWorkBookForm,
)
from .models import (
    CanteenManagerProfile,
    Category,
    Consumption,
    Ingredient,
    MealType,
    category_name_0,
    meal_type_name_0,
)

# Create your views here.

decimal_prec = getattr(settings, "DECIMAL_PREC", 2)
split_ingredient_labels = [_("(1)"), _("(2)")]

default_meal_type_name = _("Default Meal Type")
default_category_name = _("Default Category")

storage_date_header = (
    _("Storage Date"),
    _(
        'Formats like "YYYY.mm.dd", "YYYY/mm/dd", '
        + '"YYYY.mm.dd", "mm/dd", "mmdd", and "mm.dd" '
        + "are all acceptable. In short, FNSCHOOL wants to be "
        + "compatible with all the formats you like, but if "
        + "something goes wrong, you have to tell the "
        + "developers. Thank you!"
    ),
)
ingredient_name_header = (_("Ingredient Name"), _("Name of Ingredient"))
meal_type_header = (
    _("Meal Type"),
    _(
        "For example, breakfast, dinner, regular meals, "
        + "nutritious meals, etc., when generating a spreadsheet,"
        + " each meal category corresponds to a spread sheet. "
        + "If left blank, only one spreadsheet will be generated."
    ),
)

category_header = (
    _("Category"),
    _(
        "Usually there are seven categories: vegetables, meat, "
        + "grains, seasonings, eggs and milk, oils, and fruits."
    ),
)
quantity_header = (
    _("Quantity"),
    _(
        "To prevent the number of decimal places in the unit "
        + 'price from becoming too large, "quantity" is '
        + "only allowed to be an integer."
        + " If your unit price is a decimal, please use a "
        + "smaller quantity unit and then expand the "
        + "quantity to an integer."
    ),
)


total_price_header = (
    _("Total Price"),
    None,
)
quantity_unit_name_header = (
    _("Unit Name of Quantity"),
    None,
)
is_ignorable_header = (
    _("Is Ignorable"),
    _("As long as a cell has content, it will be considered " + 'as "yes".'),
)


date_patterns = [
    (r"\b\d{4}-\d{2}-\d{2}\b", "%Y-%m-%d"),
    (r"\b\d{4}/\d{2}/\d{2}\b", "%Y/%m/%d"),
    (r"\b\d{4}\.\d{2}\.\d{2}\b", "%Y.%m.%d"),
    (r"\b\d{8}\b", "%Y%m%d"),
]


def edit_canteen_manager(request):

    pass


def get_decimal_places(decimal_number):
    if not isinstance(decimal_number, Decimal):
        decimal_number = Decimal(str(decimal_number))
    tuple_rep = decimal_number.as_tuple()
    return abs(tuple_rep.exponent) if tuple_rep.exponent < 0 else 0


def split_price(total_price, quantity, prec=2):
    prec = prec
    prec_decimal = Decimal("0." + ("0" * prec))

    total_price0 = Decimal(str(total_price))
    quantity0 = Decimal(str(quantity))
    unit_price0 = total_price0 / quantity0

    unit_price_floor = unit_price0.quantize(prec_decimal, rounding=ROUND_FLOOR)

    if unit_price_floor == unit_price0:
        return [[total_price0, quantity0], [None, None]]

    total_price_floor = quantity0 * unit_price_floor
    total_price_diff = total_price0 - total_price_floor

    split_quantity = total_price_diff * Decimal(str(10**prec))

    unit_price0 = unit_price_floor
    quantity0 = quantity0 - split_quantity
    total_price0 = quantity0 * unit_price0

    unit_price1 = unit_price_floor + Decimal(str(1 / (10**prec)))
    quantity1 = split_quantity
    total_price1 = unit_price1 * quantity1

    return [[total_price0, quantity0], [total_price1, quantity1]]


@canteen_manager_required
def create_consumptions(request, ingredient_id=None):
    search_params = get_search_params_from_cookie(
        request, name="canteen/create_consumptions"
    )
    context = {}
    date_start = search_params.get("storage_date_start", None)
    if not date_start:
        ingredients = Ingredient.objects.annotate(
            total_consumed=Coalesce(
                Sum("consumptions__amount_used"), 0, output_field=IntegerField()
            )
        ).filter(
            Q(quantity__gt=F("total_consumed"))
            & Q(is_disabled=False)
            & Q(is_ignorable=False)
            & Q(user=request.user)
        )
        date_start = ingredients.order_by("storage_date").first().storage_date
        pass
    else:
        date_start = parse_date(date_start)
        pass

    date_end = search_params.get("storage_date_end", None)
    if not date_end:
        today = datetime.now().date()
        date_end = (
            today.replace(day=1) + relativedelta(months=2)
        ) - relativedelta(days=1)
        pass
    else:
        date_end = parse_date(date_end)
        if date_end <= date_start:
            date_end = date_start + timedelta(days=1)
        pass
    date_range = list(pd.date_range(start=date_start, end=date_end))
    date_range = [d.date() for d in date_range]

    if ingredient_id:
        ingredient = get_object_or_404(
            Ingredient, pk=ingredient_id, user=request.user
        )

        form_list = []
        consumptions = ingredient.consumptions.all()

        for c in consumptions:
            if c.date_of_using < ingredient.storage_date:
                c.delete()

        consumption_dates = list(set([c.date_of_using for c in consumptions]))

        for per_day in date_range:
            consumption = None
            if per_day in consumption_dates:
                consumptions_per_day = [
                    c for c in consumptions if c.date_of_using == per_day
                ]
                consumption = consumptions_per_day[0]

            else:
                consumption = Consumption()
                consumption.ingredient = ingredient
                consumption.date_of_using = per_day

            form = ConsumptionForm(instance=consumption)
            form.fields["date_of_using"].label = ""

            if per_day < ingredient.storage_date:
                form.is_disabled = True

            form_list.append(form)

        context.update({"form_list": form_list})
        return render(
            request,
            "canteen/consumption/_create.html",
            context,
        )

    queries = (
        Q(storage_date__lte=date_end)
        & Q(user=request.user)
        & Q(is_disabled=False)
        & Q(is_ignorable=False)
    )

    if search_params and "category__id" in search_params:
        category_id = search_params["category__id"]
        if category_id == "None":
            queries &= Q(category=None)
            pass
        else:
            category_id = (
                int(category_id) if category_id.isnumeric() else category_id
            )
            queries &= Q(category__id=category_id)
            pass
        context.update({"selected_category": category_id})
    else:
        context.update({"selected_category": None})

    if search_params and "meal_type__id" in search_params:
        meal_type_id = search_params["meal_type__id"]
        if meal_type_id == "None":
            queries &= Q(meal_type=None)
            pass
        else:
            meal_type_id = (
                int(meal_type_id) if meal_type_id.isnumeric() else meal_type_id
            )
            queries &= Q(meal_type__id=meal_type_id)
            pass
        context.update({"selected_meal_type": meal_type_id})
    else:
        context.update({"selected_meal_type": None})

    date_range_cp = [d.strftime("%Y-%m-%d") for d in date_range]
    months = list(set([d.strftime("%Y-%m") for d in date_range]))
    months = sorted(months, key=lambda d: int(d.split("-")[1]))
    categories = Category.objects.filter(
        user=request.user, is_disabled=False
    ).all()
    meal_types = MealType.objects.filter(
        user=request.user, is_disabled=False
    ).all()

    context.update(
        {
            "date_range": date_range_cp,
            "meal_types": meal_types,
            "months": months,
            "storage_date_start": date_start.strftime("%Y-%m-%d"),
            "storage_date_end": date_end.strftime("%Y-%m-%d"),
            "categories": categories,
            "meal_types": meal_types,
            "meal_type_names": [m.name for m in meal_types],
        }
    )

    ingredients = Ingredient.objects
    orders = get_object_orders_from_cookie(request, model=Ingredient)
    ingredients = (
        ingredients.filter(queries).order_by(*orders)
        if orders
        else ingredients.filter(queries).order_by("storage_date")
    )
    ingredients = ingredients.prefetch_related("consumptions")
    ingredients = ingredients.distinct()

    if not ingredients:
        context.update({"ingredients": ingredients, "ingredient_ids": []})
        return render(
            request,
            "canteen/consumption/create.html",
            context,
        )

    ingredients = [
        i
        for i in ingredients
        if (
            i.get_remaining_quantity(date_end) > 0
            or i.storage_date >= date_start
            or any(
                [
                    date_start <= c.date_of_using <= date_end
                    for c in i.consumptions.all()
                ]
            )
        )
    ]

    if request.GET.get("get_ordered_ids", "0") == "1":
        ordered_ids = [i.pk for i in ingredients]
        return JsonResponse({"ordered_ids": ordered_ids})
        pass

    for ingredient in ingredients:
        ingredient.quantity_used = ingredient.get_consuming_quantity(
            (date_start + timedelta(days=-1))
        ) + sum(
            [
                c.amount_used
                for c in ingredient.consumptions.all()
                if c.date_of_using > date_end
            ]
        )
    ingredient_ids = [i.id for i in ingredients]
    context.update(
        {
            "ingredients": ingredients,
            "ingredient_ids": ingredient_ids,
        }
    )

    return render(
        request,
        "canteen/consumption/create.html",
        context,
    )


@canteen_manager_required
@require_POST
def new_consumption(request):
    form = None

    posted_date_of_using = date_parser.parse(request.POST.get("date_of_using"))
    posted_amount_used = request.POST.get("amount_used")
    ingredient_id = request.POST.get("ingredient")
    ingredient = Ingredient.objects.filter(
        Q(user=request.user) & Q(pk=ingredient_id)
    ).first()
    is_new_consumption = False

    if not ingredient:
        return HttpResponse("No Ingredient.", status=202)

    consumption = Consumption.objects.filter(
        Q(date_of_using=posted_date_of_using) & Q(ingredient__id=ingredient_id)
    ).first()

    if Decimal(posted_amount_used).is_zero():
        if consumption:
            consumption_id = consumption.id
            consumption.delete()
            return HttpResponse(
                "Consumption {0} has been Deleted".format(consumption_id),
                status=201,
            )
            pass
        else:
            return HttpResponse("No Consumption.", status=202)
            pass

    if not consumption:
        consumption = Consumption()
        consumption.ingredient = ingredient
        is_new_consumption = True
        pass

    form = ConsumptionForm(request.POST, instance=consumption)

    if form.is_valid():
        consumption = form.save(commit=False)
        consumption.save()
        return HttpResponse(
            (
                "New Consumption {0} has been created.".format(consumption.id)
                if is_new_consumption
                else "Consumption {0} has been updated.".format(consumption.id)
            ),
            status=201,
        )

    return HttpResponse("Form is not valid.", status=202)


@canteen_manager_required
@require_POST
def delete_ingredients(request):
    selected_ids = request.POST.get("selected_ingredient_ids", "").strip()
    not_selected_ids_msg = _("Please select the item(s) you wish to delete.")

    if not selected_ids:
        messages.warning(request, not_selected_ids_msg)
        return redirect("canteen:list_ingredients")

    id_list = [
        int(id_str) for id_str in selected_ids.split() if id_str.isdigit()
    ]

    if not id_list:
        messages.warning(request, not_selected_ids_msg)
        return redirect("canteen:list_ingredients")
    deleted_consumption_count, ___ = Consumption.objects.filter(
        Q(ingredient__id__in=id_list) & Q(ingredient__user=request.user)
    ).delete()
    deleted_ingredient_count, ___ = Ingredient.objects.filter(
        Q(id__in=id_list) & Q(user=request.user)
    ).delete()
    messages.success(
        request,
        (
            _("{0} ingredients have been deleted.")
            if deleted_ingredient_count > 1
            else _("{0} ingredient has been deleted.")
        ).format(deleted_ingredient_count)
        + " "
        + (
            _("{0} consumptions have been deleted.")
            if deleted_consumption_count > 1
            else _("{0} consumption has been deleted.")
        ).format(deleted_consumption_count),
    )

    next_url = request.POST.get("next")
    return redirect(next_url)


@canteen_manager_required
def delete_ingredient(request, ingredient_id):
    ingredient = get_object_or_404(
        Ingredient, pk=ingredient_id, user=request.user
    )

    if request.method == "POST":
        if ingredient.user == request.user:
            ingredient.delete()
            return render(
                request,
                "canteen/close.html",
            )

    form = IngredientForm(instance=ingredient)
    return render(request, "canteen/ingredient/delete.html", {"form": form})


@canteen_manager_required
def edit_ingredient(request, ingredient_id):
    ingredient = get_object_or_404(
        Ingredient, pk=ingredient_id, user=request.user
    )
    ingredient_name = ingredient.name
    ingredient_category = ingredient.category

    if request.method == "POST":

        total_price = request.POST.get("total_price")
        quantity = request.POST.get("quantity")

        [total_price0, quantity0], [total_price1, quantity1] = split_price(
            total_price, quantity
        )

        form = IngredientForm(request.POST, instance=ingredient)
        if total_price1:
            unit_price_error_msg = _(
                "The unit pricei ({unit_price}) has more than {decimal_prec} decimal places and cannot be saved. Please modify it again."
            ).format(
                unit_price=(
                    Decimal(str(total_price)) / Decimal(str(float(quantity)))
                ).normalize(),
                decimal_prec=decimal_prec,
            )
            form.add_error("total_price", unit_price_error_msg)
            form.add_error("quantity", unit_price_error_msg)
            form.fields["total_price"].widget.attrs.update({"autofocus": ""})
            return render(
                request, "canteen/ingredient/update.html", {"form": form}
            )

        elif form.is_valid():
            form_category = form.cleaned_data["category"] or None
            if (
                not ingredient_category
                or ingredient_category.name in [None, ""]
            ) and form_category:
                form_name = form.cleaned_data["name"]
                ingredient_name = ingredient_name.replace(
                    split_ingredient_labels[0], ""
                ).replace(split_ingredient_labels[1], "")
                ingredient_names = [
                    ingredient_name,
                    ingredient_name + split_ingredient_labels[0],
                    ingredient_name + split_ingredient_labels[1],
                ]
                Ingredient.objects.filter(
                    Q(name__in=ingredient_names)
                    & (
                        Q(category=None)
                        | Q(category__name=None)
                        | Q(category__name="")
                    )
                    & Q(user=request.user)
                    & Q(is_disabled=False)
                ).update(category=form_category)
            form.save()
            return render(
                request,
                "canteen/close.html",
            )
        else:
            pass
    else:
        form = IngredientForm(instance=ingredient)
        form.fields["meal_type"].queryset = MealType.objects.filter(
            user=request.user, is_disabled=False
        ).distinct()
        form.fields["category"].queryset = Category.objects.filter(
            user=request.user, is_disabled=False
        ).distinct()

    return render(request, "canteen/ingredient/update.html", {"form": form})


class IngredientListView(CanteenManagerRequiredMixin, FNListView):
    model = Ingredient
    template_name = "canteen/ingredient_list.html"
    context_object_name = "ingredients"
    paginate_by = 20
    max_page_size = 200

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


@canteen_manager_required
def list_ingredients(request):
    search_params = get_search_params_from_cookie(request)
    search_query = search_params.get("q", None)
    search_query_cp = search_query or ""
    fields = [
        f
        for f in Ingredient._meta.fields
        if f.name in IngredientForm._meta.fields
    ]
    context = {}

    ingredients = Ingredient.objects
    queries = Q(user=request.user)
    search_query_dates = []
    if search_query:
        for pattern, fmt in date_patterns:
            matches = re.findall(pattern, search_query)
            for match in matches:
                try:
                    date_obj = datetime.strptime(match, fmt).date()
                    search_query_dates.append(date_obj)
                    search_query = search_query.replace(match, "")
                except ValueError:
                    continue

        if len(search_query_dates) > 1:
            queries &= Q(storage_date__gte=min(search_query_dates))
            queries &= Q(storage_date__lte=max(search_query_dates))
        elif len(search_query_dates) == 1:
            queries &= Q(storage_date=search_query_dates[0])

        unit_names = (
            Ingredient.objects.filter(user=request.user)
            .values("quantity_unit_name")
            .distinct()
        )
        unit_names = [
            c.get("quantity_unit_name")
            for c in unit_names
            if c.get("quantity_unit_name") in str(search_query)
        ]
        for unit_name in unit_names:
            queries &= Q(quantity_unit_name__icontains=unit_name)
            search_query = search_query.replace(unit_name, "")

        categories = (
            Ingredient.objects.filter(user=request.user)
            .values("category__name")
            .distinct()
        )

        categories_new = []
        for c in categories:
            category__name = c.get("category__name")
            if category__name and category__name in search_query:
                categories_new.append(category__name)

        categories = categories_new

        for category in categories:
            queries &= Q(category__name__icontains=category)
            search_query = search_query.replace(category, "")

        meal_types = (
            Ingredient.objects.filter(user=request.user)
            .values("meal_type__name")
            .distinct()
        )
        meal_types = [
            m.get("meal_type__name")
            for m in meal_types
            if m.get("meal_type__name") in search_query
        ]
        for meal_type in meal_types:
            queries &= Q(meal_type__name__icontains=meal_type)
            search_query = search_query.replace(meal_type, "")

        nums = re.findall(r"\d+(?:\.\d+)?", search_query)
        nums_cp = nums
        nums = [Decimal(n) for n in nums]
        if not nums:
            pass
        elif len(nums) > 1:
            num_range = [min(nums), max(nums)]
            queries &= Q(quantity__range=num_range) | Q(
                total_price__range=num_range
            )
        else:
            num = nums[0]
            queries &= Q(quantity=num) | Q(total_price=num)
        for n in nums_cp:
            search_query = search_query.replace(n, "")

        names = re.split(r"\s+", search_query)
        name_queries = Q()
        for name in names:
            name_queries |= Q(name__icontains=name)
        queries &= name_queries

    if search_params and "category" in search_params:
        category_id = search_params["category"]
        if category_id == "None":
            queries &= Q(category=None)
            pass
        else:
            category_id = (
                int(category_id) if category_id.isnumeric() else category_id
            )
            queries &= Q(category__id=category_id)
            pass
        context.update({"selected_category": category_id})
    else:
        context.update({"selected_category": None})

    if search_params and "meal_type" in search_params:
        meal_type_id = search_params["meal_type"]
        if meal_type_id == "None":
            queries &= Q(meal_type=None)
            pass
        else:
            meal_type_id = (
                int(meal_type_id) if meal_type_id.isnumeric() else meal_type_id
            )
            queries &= Q(meal_type__id=meal_type_id)
            pass
        context.update({"selected_meal_type": meal_type_id})
    else:
        context.update({"selected_meal_type": None})

    ingredients = ingredients.filter(queries)

    if ingredients.count():
        orders = get_object_orders_from_cookie(request, model=Ingredient)
        if len(orders) < 1:
            ingredients = ingredients.order_by("storage_date", "category")
        else:
            ingredients = ingredients.order_by(*orders)

    page_size = int(search_params.get("page_size", 10))
    ingredients_len = len(ingredients)
    paginator = Paginator(ingredients, page_size)
    page_number = int(search_params.get("page", 1))
    page_obj = paginator.get_page(page_number)

    meal_types = list(
        set(
            [
                i.meal_type
                for i in ingredients
                if i.meal_type and not i.meal_type.is_disabled
            ]
        )
    )
    total_price_title = ""
    total_price = Decimal("0.0")
    storage_months = (
        Ingredient.objects.annotate(month=TruncMonth("storage_date"))
        .values_list("month", flat=True)
        .distinct()
    )

    storage_months = sorted(storage_months, reverse=True)

    for month in storage_months:
        month_total_price = Decimal("0.0")
        month_total_price_title = ""

        for meal_type in meal_types:
            meal_type_total_price = sum(
                ingredients.filter(
                    Q(meal_type=meal_type)
                    & Q(storage_date__year=month.year)
                    & Q(storage_date__month=month.month)
                ).values_list("total_price", flat=True)
            )
            meal_type_total_price = Decimal(meal_type_total_price)
            month_total_price += meal_type_total_price
            total_price += meal_type_total_price
            month_total_price_title += "+" + _(
                "{meal_type}:{meal_type_total_price}"
            ).format(
                meal_type=meal_type.name,
                meal_type_total_price=meal_type_total_price.normalize(),
            )
            pass

        total_price_title += (
            "\n"
            + _("{month}:{total_price}").format(
                month=_("{year}.{month}").format(
                    year=month.year, month=f"{month.month:0>2}"
                ),
                total_price=month_total_price.normalize(),
            )
            + "="
        ) + month_total_price_title[1:]
        month_total_price_title = None
        month_total_price = None

    total_price_title = str(total_price.normalize()) + total_price_title
    categories = Category.objects.filter(
        user=request.user, is_disabled=False
    ).all()
    meal_types = MealType.objects.filter(
        user=request.user, is_disabled=False
    ).all()

    context.update(
        {
            "page_obj": page_obj,
            "search_query": search_query_cp,
            "page_size": page_size,
            "total_price_title": total_price_title,
            "ingredients_len": ingredients_len,
            "categories": categories,
            "meal_types": meal_types,
        }
    )
    return render(request, "canteen/ingredient/list.html", context)


def create_ingredients(request):
    if request.method == "POST":
        form = PurchasedIngredientsWorkBookForm(request.POST, request.FILES)
        if form.is_valid():
            workbook_file = request.FILES["workbook_file"]

            if not workbook_file.name.endswith(".xlsx"):
                return HttpResponse(_('Please upload a file in "xlsx" format.'))

            df = pd.read_excel(workbook_file)
            saved_ingredients = (
                Ingredient.objects.filter(
                    Q(user=request.user) & Q(is_disabled=False)
                )
                .select_related("category")
                .only("name", "quantity_unit_name", "category__name")
            )

            new_ingredients = []
            for index, row in df.iterrows():
                category_name = row[category_header[0]]
                category_name = (
                    None if pd.isnull(category_name) else category_name
                )
                meal_type_name = row[meal_type_header[0]]
                meal_type_name = (
                    None if pd.isnull(meal_type_name) else meal_type_name
                )
                name = row[ingredient_name_header[0]]

                category = None

                if category_name:
                    named_category = Category.objects.filter(
                        Q(name=category_name) & Q(user=request.user)
                    ).first()

                    if named_category:
                        category = named_category
                    else:
                        new_category = Category.objects.create(
                            user=request.user,
                            name=category_name,
                        )
                        category = new_category
                else:
                    saved_categories = [
                        i.category
                        for i in saved_ingredients
                        if i.name == name and i.name != ""
                    ]
                    if saved_categories:
                        category = saved_categories[0]
                    else:
                        category_0 = Category.objects.filter(
                            Q(user=request.user) & Q(name__in=["", None])
                        ).first()
                        if not category_0:
                            category = None
                        else:
                            category = category_0

                meal_type = None
                if not meal_type_name:
                    meal_type_name = default_meal_type_name
                meal_type = MealType.objects.filter(
                    Q(name=meal_type_name) & Q(user=request.user)
                ).first()
                if not meal_type:
                    meal_type = MealType.objects.create(
                        user=request.user, name=meal_type_name
                    )

                storage_date = row[storage_date_header[0]]
                storage_date = date_parser.parse(str(storage_date))

                quantity_unit_name = row[quantity_unit_name_header[0]]
                if not quantity_unit_name:
                    if saved_ingredients:
                        quantity_unit_names = [
                            i.quantity_unit_name
                            for i in saved_ingredients
                            if i.name == name
                        ]
                        quantity_unit_name = (
                            quantity_unit_names[0]
                            if quantity_unit_names
                            else ""
                        )
                    else:
                        quantity_unit_name = (
                            quantity_unit_names[0]
                            if quantity_unit_names
                            else ""
                        )

                is_ignorable = not pd.isnull(row[is_ignorable_header[0]])

                total_price0 = row[total_price_header[0]]
                quantity0 = row[quantity_header[0]]

                [total_price0, quantity0], [total_price1, quantity1] = (
                    split_price(total_price0, quantity0)
                )

                if total_price1:
                    new_ingredients.append(
                        Ingredient(
                            user=request.user,
                            storage_date=storage_date,
                            name=name + split_ingredient_labels[0],
                            meal_type=meal_type,
                            category=category,
                            quantity=quantity1,
                            total_price=total_price1,
                            quantity_unit_name=quantity_unit_name,
                            is_ignorable=is_ignorable,
                        )
                    )
                    name = name + split_ingredient_labels[1]

                new_ingredients.append(
                    Ingredient(
                        user=request.user,
                        storage_date=storage_date,
                        name=name,
                        meal_type=meal_type,
                        category=category,
                        quantity=quantity0,
                        total_price=total_price0,
                        quantity_unit_name=quantity_unit_name,
                        is_ignorable=is_ignorable,
                    )
                )
            Ingredient.objects.bulk_create(new_ingredients)

            return redirect("canteen:close_window")

    else:
        form = PurchasedIngredientsWorkBookForm()
    return render(request, "canteen/ingredient/create.html", {"form": form})


def get_template_workbook_of_purchased_ingredients(request):
    global storage_date_header, ingredient_name_header, meal_type_header
    global quantity_header, quantity_unit_name_header, total_price_header
    global is_ignorable_header
    local = get_local(request=request)
    headers = [
        storage_date_header,
        ingredient_name_header,
        meal_type_header,
        category_header,
        quantity_header,
        quantity_unit_name_header,
        total_price_header,
        is_ignorable_header,
    ]

    wb = Workbook()
    ws = wb.active
    ws.title = _("Purchased Ingredients Sheet")

    for i, (h, c) in enumerate(headers):
        h_cell = ws.cell(1, i + 1)

        center_alignment = Alignment(horizontal="center", vertical="center")
        h_cell.alignment = center_alignment

        mono_font = Font(
            name="Mono",
            size=12,
        )
        h_cell.font = mono_font

        h_cell.value = h
        column_letter = get_column_letter(i + 1)
        hans_len = local.get_char_count(h)
        hans_len = (hans_len + 2) if hans_len else hans_len
        ws.column_dimensions[column_letter].width = len(h) + hans_len + 2
        if c:
            h_cell.comment = Comment(c, _("the FNSCHOOL Authors"))
    ws.freeze_panes = "B2"
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    response = HttpResponse(
        buffer,
        content_type=(
            "application/"
            + "vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ),
    )
    today = datetime.now().date()
    last_month = today + relativedelta(months=-1, day=1)
    filename = (
        _("Purchased Ingredients WorkBook ({0})").format(
            last_month.strftime("%Y%m")
        )
        + ".xlsx"
    )

    encoded_filename = escape_uri_path(filename)
    response["Content-Disposition"] = (
        f'attachment; filename="{encoded_filename}"'
    )

    return response


def close_window(request):
    return render(request, "canteen/close.html")


def generate_spreadsheet(request, month):
    from .workbook.generate import get_workbook_zip

    datetime_now = datetime.now()
    timestamp = datetime_now.strftime("%Y%m%d%H%M%S")
    buffer = get_workbook_zip(request, month, timestamp)
    filename = (
        _(
            "Canteen Daybook WorkBook ({month}) of {affiliation} ({timestamp})"
        ).format(
            month=month.replace("-", ""),
            affiliation=request.user.canteen_manager_profile.affiliation,
            timestamp=timestamp,
        )
        + ".zip"
    )
    filename = escape_uri_path(filename)
    response = HttpResponse(buffer, content_type="application/zip")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'

    return response


class MealTypeDeleteView(LoginRequiredMixin, FNDeleteView):
    model = MealType
    template_name = "canteen/meal_type/delete.html"
    success_url = reverse_lazy("canteen:close_window")
    context_object_name = "meal_type"

    def get_object(self, queryset=None):
        meal_type = super().get_object(queryset)
        if meal_type.user != self.request.user:
            raise Http404()
        return meal_type


class MealTypeUpdateView(LoginRequiredMixin, FNUpdateView):
    model = MealType
    template_name = "canteen/meal_type/update.html"
    success_url = reverse_lazy("canteen:close_window")
    form_class = MealTypeForm

    def get_object(self, queryset=None):
        meal_type = super().get_object(queryset)
        if meal_type.user != self.request.user:
            raise Http404()
        return meal_type

    def get_initial(self):
        return {"user": self.request.user, "created_at": datetime.now().date}


class MealTypeCreateView(LoginRequiredMixin, FNCreateView):
    model = MealType
    template_name = "canteen/meal_type/create.html"
    success_url = reverse_lazy("canteen:close_window")
    form_class = MealTypeForm

    def get_initial(self):
        return {"user": self.request.user, "created_at": datetime.now().date}

    def form_valid(self, form):
        meal_type_saved = MealType.objects.filter(
            Q(name=form.instance.name) & Q(user=self.request.user)
        ).first()
        if meal_type_saved:
            return redirect("canteen:close_window")
        form.instance.user = self.request.user
        form.instance.created_at = datetime.now().date()
        return super().form_valid(form)


class MealTypeListView(LoginRequiredMixin, FNListView):
    model = MealType
    template_name = "canteen/meal_type/list.html"
    context_object_name = "meal_types"
    ordering = ["-created_at"]

    paginate_by = 10
    paginate_orphans = 2

    def get_ordering(self):
        request = self.request
        self.ordering = get_object_orders_from_cookie(request, model=self.model)
        return self.ordering

    def paginate_queryset(self, queryset, page_size):
        search_params = get_search_params_from_cookie(self.request)
        page = int(search_params.get("page", 1))
        self.kwargs[self.page_kwarg] = page
        return super().paginate_queryset(queryset, page_size)

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.filter(user=self.request.user)
        return queryset

    def get_paginate_by(self, queryset):
        search_params = get_search_params_from_cookie(self.request)
        page_size = int(search_params.get("page_size", self.paginate_by))
        return page_size


class CategoryDeleteView(LoginRequiredMixin, FNDeleteView):
    model = Category
    template_name = "canteen/category/delete.html"
    success_url = reverse_lazy("canteen:close_window")
    context_object_name = "category"

    def get_object(self, queryset=None):
        category = super().get_object(queryset)
        if category.user != self.request.user:
            raise Http404()
        return category


class CategoryUpdateView(LoginRequiredMixin, FNUpdateView):
    model = Category
    template_name = "canteen/category/update.html"
    success_url = reverse_lazy("canteen:close_window")
    form_class = CategoryForm

    def get_object(self, queryset=None):
        category = super().get_object(queryset)
        if category.user != self.request.user:
            raise Http404()
        return category

    def get_initial(self):
        return {"user": self.request.user, "created_at": datetime.now().date}


class CategoryCreateView(LoginRequiredMixin, FNCreateView):
    model = Category
    template_name = "canteen/category/create.html"
    success_url = reverse_lazy("canteen:close_window")
    form_class = CategoryForm

    def get_initial(self):
        return {"user": self.request.user, "created_at": datetime.now().date}

    def form_valid(self, form):
        category_saved = Category.objects.filter(
            Q(name=form.instance.name) & Q(user=self.request.user)
        ).first()
        if category_saved:
            return redirect("canteen:close_window")
        form.instance.user = self.request.user
        form.instance.created_at = datetime.now().date()
        return super().form_valid(form)


class CategoryListView(LoginRequiredMixin, FNListView):
    model = Category
    template_name = "canteen/category/list.html"
    context_object_name = "categories"

    paginate_by = 10
    paginate_orphans = 2

    def get_ordering(self):
        request = self.request
        self.ordering = get_object_orders_from_cookie(request, model=self.model)
        return self.ordering

    def paginate_queryset(self, queryset, page_size):
        search_params = get_search_params_from_cookie(self.request)
        page = int(search_params.get("page", 1))
        self.kwargs[self.page_kwarg] = page
        return super().paginate_queryset(queryset, page_size)

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.filter(user=self.request.user)
        return queryset

    def get_paginate_by(self, queryset):
        search_params = get_search_params_from_cookie(self.request)
        page_size = int(search_params.get("page_size", self.paginate_by))
        self.paginate_by = page_size
        return self.paginate_by


class IngredientCreateView(LoginRequiredMixin, FNCreateView):
    model = Ingredient
    template_name = "canteen/ingredient/create_one.html"
    success_url = reverse_lazy("canteen:close_window")
    form_class = IngredientForm

    def get_initial(self):
        return {
            "user": self.request.user,
            "storage_date": datetime.now().date(),
        }

    def form_valid(self, form):
        form.instance.user = self.request.user
        total_price = form.instance.total_price
        quantity = form.instance.quantity

        [total_price0, quantity0], [total_price1, quantity1] = split_price(
            total_price, quantity
        )

        if form.is_valid() and total_price1:
            Ingredient.objects.create(
                user=form.instance.user,
                storage_date=form.instance.storage_date,
                name=form.instance.name + _("(2)"),
                meal_type=form.instance.meal_type,
                category=form.instance.category,
                quantity=quantity1,
                total_price=total_price1,
                quantity_unit_name=form.instance.quantity_unit_name,
                is_ignorable=form.instance.is_ignorable,
            )
            form.instance.name = form.instance.name + _("(1)")

        form.instance.total_price = total_price0
        form.instance.quantity = quantity0

        return super().form_valid(form)


@login_required
def edit_canteen_manager_profile(request):
    if hasattr(request.user, "canteen_manager_profile"):
        instance = request.user.canteen_manager_profile
    else:
        instance = None

    if request.method == "POST":
        form = CanteenManagerProfileForm(request.POST, instance=instance)
        next_url = request.POST.get("next")

        if form.is_valid():
            canteen_manager_profile = form.save(commit=False)
            if not instance:
                canteen_manager_profile.user = request.user
            canteen_manager_profile.save()
            messages.success(
                request, _("Canteen manager profile saved successfully.")
            )

            if next_url:
                return redirect(next_url)
            return redirect("canteen:list_ingredients")
    else:
        form = CanteenManagerProfileForm(instance=instance)
        next_url = request.GET.get("next", "")

    return render(
        request,
        "canteen/canteen_manager_profile/edit.html",
        {
            "form": form,
            "user": request.user,
            "is_create": instance is None,
            "next": next_url,
        },
    )


# The end.
