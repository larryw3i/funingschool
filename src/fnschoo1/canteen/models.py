import re
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator

# Create your models here.
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _
from fnprofile.models import Fnuser

meal_type_name_0 = _("Meal type 0")
category_name_0 = _("Category Name 0")

yes_str = _("Yes")
no_str = _("No")


class CanteenManagerProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="canteen_manager_profile",
    )

    affiliation = models.CharField(
        max_length=256, blank=True, null=True, verbose_name=_("Affiliation")
    )

    superior_department = models.CharField(
        max_length=256,
        blank=True,
        null=True,
        verbose_name=_("Superior department"),
    )
    nationality_i18n = models.JSONField(
        _("Nationality"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Nationality of the user"),
    )

    administrative_level_1_i18n = models.JSONField(
        _("Administrative Level 1"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 1 administrative division (e.g. province)"),
    )
    administrative_level_2_i18n = models.JSONField(
        _("Administrative Level 2"),
        default=dict,
        blank=True,
        null=True,
        help_text=_(
            "Level 2 administrative division (e.g. state / prefecture)"
        ),
    )
    administrative_level_3_i18n = models.JSONField(
        _("Administrative Level 3"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 3 administrative division (e.g. county / city)"),
    )
    administrative_level_4_i18n = models.JSONField(
        _("Administrative Level 4"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 4 administrative division (e.g. township)"),
    )
    administrative_level_5_i18n = models.JSONField(
        _("Administrative Level 5"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 5 administrative division (e.g. village group)"),
    )
    administrative_level_6_i18n = models.JSONField(
        _("Administrative Level 6 (Reserved)"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 6 administrative division (reserved)"),
    )

    household_note = models.TextField(
        _("Household Note"),
        max_length=512,
        blank=True,
        null=True,
        help_text=_("Household registration note"),
    )

    created_at = models.DateTimeField(
        _("Created At"),
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        _("Updated At"),
        auto_now=True,
    )

    class Meta:
        verbose_name = _("Manager information")
        verbose_name_plural = _("Manager information")

    def __str__(self):
        return _("{0}'s information").format(self.user.username)


class MealType(models.Model):
    user = models.ForeignKey(
        to=settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="meal_types",
        verbose_name=_("Ingredient meal type"),
    )
    name = models.CharField(
        max_length=100, null=True, blank=True, verbose_name=_("Meal type name")
    )
    abbreviation = models.CharField(
        null=True, blank=True, max_length=100, verbose_name=_("Abbreviation")
    )
    created_at = models.DateTimeField(
        null=True,
        blank=True,
        auto_now_add=True,
        verbose_name=_("Creating Date"),
    )
    updated_at = models.DateTimeField(
        null=True, blank=True, auto_now=True, verbose_name=_("Time of updating")
    )

    is_disabled = models.BooleanField(
        default=False, verbose_name=_("Is Disabled")
    )

    def __str__(self):
        return self.abbreviation or self.name or _("(None)")

    @property
    def is_disabled_t(self):
        return yes_str if self.is_disabled else no_str

    @property
    def abbreviation_t(self):
        return self.abbreviation or _("None")

    @property
    def ingredients_count(self):
        return self.ingredients.filter(is_disabled=False).count()


class Category(models.Model):
    user = models.ForeignKey(
        to=settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="categories",
        verbose_name=_("Ingredient category"),
    )
    name = models.CharField(
        max_length=100, null=True, blank=True, verbose_name=_("Category name")
    )
    abbreviation = models.CharField(
        null=True, blank=True, max_length=100, verbose_name=_("abbreviation")
    )
    created_at = models.DateTimeField(
        null=True, auto_now_add=True, verbose_name=_("Creating Date")
    )
    updated_at = models.DateTimeField(
        null=True, blank=True, auto_now=True, verbose_name=_("Time of updating")
    )

    is_disabled = models.BooleanField(
        default=False, verbose_name=_("Is Disabled")
    )
    priority = models.IntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
        ],
        verbose_name=_("Category Priority"),
    )

    class Meta:
        ordering = ["priority"]

    def __str__(self):
        return self.abbreviation or self.name or _("(None)")

    @property
    def ingredients_count(self):
        return self.ingredients.filter(is_disabled=False).count()

    @property
    def abbreviation_t(self):
        return self.abbreviation or _("None")


class Ingredient(models.Model):

    user = models.ForeignKey(
        to=settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ingredients",
        verbose_name=_("User"),
    )

    storage_date = models.DateField(
        verbose_name=_("Storage Date"), null=False, blank=False
    )

    created_at = models.DateTimeField(
        null=True,
        blank=True,
        auto_now_add=True,
        verbose_name=_("Time of creating"),
    )

    updated_at = models.DateTimeField(
        null=True, blank=True, auto_now=True, verbose_name=_("Time of updating")
    )

    name = models.CharField(max_length=100, verbose_name=_("Ingredient Name"))
    meal_type = models.ForeignKey(
        MealType,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="ingredients",
        verbose_name=_("Ingredient Meal Type"),
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="ingredients",
        verbose_name=_("Ingredient Category"),
    )
    quantity = models.IntegerField(
        validators=[
            MinValueValidator(0),
        ],
        default=0,
        verbose_name=_("Ingredient Quantity"),
    )
    quantity_unit_name = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name=_("Unit Name of Ingredient Quantity"),
    )

    total_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name=_("Ingredient Total Price"),
    )

    is_ignorable = models.BooleanField(
        default=False, verbose_name=_("Is Ingredient Ignorable")
    )
    is_disabled = models.BooleanField(
        default=False, verbose_name=_("Is Ingredient Disabled")
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.quantity_used = 0

    @property
    def unit_price(self):
        if self.quantity > 0:
            return self.total_price / self.quantity
        return Decimal("0.0")

    @property
    def cleaned_consumptions(self):
        consumptions = self.consumptions.all()
        return consumptions

    @property
    def consuming_quantity(self):
        consumptions = self.cleaned_consumptions
        if not consumptions:
            return 0
        quantity = sum([c.amount_used for c in consumptions])
        return quantity

    def get_consuming_quantity(self, final_time):
        if self.storage_date > final_time:
            return 0
        consumptions = self.cleaned_consumptions
        if not consumptions:
            return 0
        quantity = sum(
            [
                c.amount_used
                for c in consumptions
                if c.date_of_using <= final_time
            ]
        )
        return quantity

    def get_remaining_quantity(self, final_time):
        if self.storage_date > final_time:
            return 0
        return self.quantity - self.get_consuming_quantity(final_time)

    @property
    def remaining_quantity(self):
        consumptions = self.cleaned_consumptions
        if not consumptions:
            return self.quantity
        quantity = self.quantity - sum([c.amount_used for c in consumptions])
        return quantity

    class Meta:
        ordering = ["-storage_date"]
        verbose_name = "Ingredient"
        verbose_name_plural = _("Ingredient List")

    def __str__(self):
        return (
            f"{self.name} ({self.storage_date})" if self.name else _("(None)")
        )

    @property
    def is_ignorable_t(self):
        return yes_str if self.is_ignorable else no_str

    @property
    def is_disabled_t(self):
        return yes_str if self.is_disabled else no_str

    @property
    def category_t(self):
        return (
            (self.category.abbreviation or self.category.name)
            if self.category
            else _("(None)")
        )

    @property
    def meal_type_t(self):
        return (
            (self.meal_type.abbreviation or self.meal_type.name)
            if self.meal_type
            else _("(None)")
        )


class Consumption(models.Model):
    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.CASCADE,
        related_name="consumptions",
        verbose_name=_("Ingredient"),
    )

    date_of_using = models.DateField(verbose_name=_("Date"))
    amount_used = models.IntegerField(
        verbose_name=_("Consuming Quantity"),
        validators=[MinValueValidator(0)],
    )

    created_at = models.DateTimeField(
        null=True,
        blank=True,
        auto_now_add=True,
        verbose_name=_("Time of creating"),
    )

    updated_at = models.DateTimeField(
        null=True, blank=True, auto_now=True, verbose_name=_("Time of updating")
    )

    class Meta:

        verbose_name = _("Consumption Record")
        verbose_name_plural = _("Consumption Records")
        ordering = ["-date_of_using"]
        constraints = [
            models.UniqueConstraint(
                fields=["ingredient", "date_of_using"],
                name="unique_ingredient_date_of_using",
            )
        ]

    def __str__(self):
        return _("{0} of {1} was consumed on {2} .").format(
            str(self.amount_used) + self.ingredient.quantity_unit_name,
            self.ingredient.name,
            self.date_of_using,
        )


# The end.
