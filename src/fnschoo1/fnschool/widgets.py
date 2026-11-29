"""
HTML Widget classes
"""

import copy
import datetime
import warnings
from collections import defaultdict
from graphlib import CycleError, TopologicalSorter
from itertools import chain

from django.forms.utils import flatatt, to_current_timezone
from django.forms.widgets import Select, Widget
from django.templatetags.static import static
from django.utils import formats
from django.utils.choices import normalize_choices
from django.utils.dates import MONTHS
from django.utils.formats import get_format
from django.utils.html import format_html, html_safe
from django.utils.regex_helper import _lazy_re_compile
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy as _


class SelectTimeWidget(Widget):
    none_value = ("", "---")
    hour_field = "%s_hour"
    minute_field = "%s_minute"
    second_field = "%s_second"
    template_name = "forms/widgets/select_time.html"
    input_type = "select"
    select_widget = Select
    time_re = _lazy_re_compile(r"(\d\d?):(\d\d?)(?::(\d\d?))?$")
    use_fieldset = True

    def __init__(
        self,
        attrs=None,
        hours=None,
        minutes=None,
        seconds=None,
        empty_label=None,
    ):
        self.attrs = attrs or {}

        self.hours = list(hours) if hours else list(range(0, 24))
        self.minutes = list(minutes) if minutes else list(range(0, 60))
        self.seconds = list(seconds) if seconds else list(range(0, 60))

        if isinstance(empty_label, (list, tuple)):
            if len(empty_label) != 3:
                raise ValueError("empty_label list/tuple must have 3 elements.")
            self.hour_none_value = ("", empty_label[0])
            self.minute_none_value = ("", empty_label[1])
            self.second_none_value = ("", empty_label[2])
        else:
            if empty_label is not None:
                self.none_value = ("", empty_label)
            self.hour_none_value = self.none_value
            self.minute_none_value = self.none_value
            self.second_none_value = self.none_value

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        time_context = {}

        hour_choices = [("%02d" % h, "%02d" % h) for h in self.hours]
        if not self.is_required:
            hour_choices.insert(0, self.hour_none_value)
        hour_name = self.hour_field % name
        time_context["hour"] = self.select_widget(
            attrs, choices=hour_choices
        ).get_context(
            name=hour_name,
            value=context["widget"]["value"]["hour"],
            attrs={**context["widget"]["attrs"], "id": "id_%s" % hour_name},
        )

        minute_choices = [("%02d" % m, "%02d" % m) for m in self.minutes]
        if not self.is_required:
            minute_choices.insert(0, self.minute_none_value)
        minute_name = self.minute_field % name
        time_context["minute"] = self.select_widget(
            attrs, choices=minute_choices
        ).get_context(
            name=minute_name,
            value=context["widget"]["value"]["minute"],
            attrs={**context["widget"]["attrs"], "id": "id_%s" % minute_name},
        )

        second_choices = [("%02d" % s, "%02d" % s) for s in self.seconds]
        if not self.is_required:
            second_choices.insert(0, self.second_none_value)
        second_name = self.second_field % name
        time_context["second"] = self.select_widget(
            attrs, choices=second_choices
        ).get_context(
            name=second_name,
            value=context["widget"]["value"]["second"],
            attrs={**context["widget"]["attrs"], "id": "id_%s" % second_name},
        )

        subwidgets = []
        for field in self._parse_time_order():
            subwidgets.append(time_context[field]["widget"])
        context["widget"]["subwidgets"] = subwidgets
        return context

    def format_value(self, value):
        """
        Return a dict containing hour/minute/second.
        Use dict instead of datetime.time so invalid values like '99:99'
        can still render back for correction.
        """
        hour = minute = second = None
        if isinstance(value, (datetime.time, datetime.datetime)):
            hour, minute, second = value.hour, value.minute, value.second
        elif isinstance(value, str):
            match = self.time_re.match(value.strip())
            if match:
                hour, minute = int(match.group(1)), int(match.group(2))
                second = int(match.group(3)) if match.group(3) else 0
            else:
                input_format = get_format("TIME_INPUT_FORMATS")[0]
                try:
                    t = datetime.datetime.strptime(value, input_format).time()
                    hour, minute, second = t.hour, t.minute, t.second
                except (ValueError, TypeError):
                    pass
        return {
            "hour": "" if hour is None else "%02d" % hour,
            "minute": "" if minute is None else "%02d" % minute,
            "second": "" if second is None else "%02d" % second,
        }

    @staticmethod
    def _parse_time_order():
        yield "hour"
        yield "minute"
        yield "second"

    def id_for_label(self, id_):
        for first_select in self._parse_time_order():
            return "%s_%s" % (id_, first_select)
        return "%s_hour" % id_

    def value_from_datadict(self, data, files, name):
        h = data.get(self.hour_field % name)
        m = data.get(self.minute_field % name)
        s = data.get(self.second_field % name)
        if h == m == s == "":
            return None
        if h is not None and m is not None and s is not None:
            try:
                time_value = datetime.time(
                    int(h or 0), int(m or 0), int(s or 0)
                )
            except ValueError:
                return "%s:%s:%s" % (h or 0, m or 0, s or 0)
            return time_value.isoformat()
        return data.get(name)

    def value_omitted_from_data(self, data, files, name):
        return not any(
            ("{}_{}".format(name, part) in data)
            for part in ("hour", "minute", "second")
        )


# The end.
