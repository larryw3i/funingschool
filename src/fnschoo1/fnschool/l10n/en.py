import calendar
import io
import math
import os
import random
import re
import zipfile
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from django.utils import translation
from django.utils.module_loading import import_string
from django.utils.translation import gettext_lazy as _
from fnschool.local.base import LocalHelper


class EnLocalHelper(LocalHelper):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        pass

    def get_char_count(self, text):
        return len(text)

    def get_monetary_amount(self, num):
        return num


def get_locale(*args, **kwargs):
    local = EnLocalHelper(*args, **kwargs)
    return local


# The end.
