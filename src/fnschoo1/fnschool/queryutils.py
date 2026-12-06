import re
from typing import Optional, Tuple

from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from .dateutils import parse_date
from .modelutils import get_model_fields, get_model_verbosename_field_map


def get_field_lookup_trans():
    qfield_tran_values = {
        "__exact": [
            _("q___exact"),
        ],
        "__iexact": [
            _("q___iexact"),
        ],
        "__contains": [
            _("q___contains"),
        ],
        "__icontains": [
            _("q___icontains"),
        ],
        "__startswith": [
            _("q___startswith"),
        ],
        "__istartswith": [
            _("q___istartswith"),
        ],
        "__endswith": [
            _("q___endswith"),
        ],
        "__iendswith": [
            _("q___iendswith"),
        ],
        "__regex": [
            _("q___regex"),
        ],
        "__iregex": [
            _("q___iregex"),
        ],
        "__gt": [
            _("q___gt"),
        ],
        "__gte": [
            _("q___gte"),
        ],
        "__lt": [
            _("q___lt"),
        ],
        "__lte": [
            _("q___lte"),
        ],
        "__range": [
            _("q___range"),
        ],
        "__in": [
            _("q___in"),
        ],
        "__date": [
            _("q___date"),
        ],
        "__year": [
            _("q___year"),
        ],
        "__month": [
            _("q___month"),
        ],
        "__day": [
            _("q___day"),
        ],
        "__week": [
            _("q___week"),
        ],
        "__week_day": [
            _("q___week_day"),
        ],
        "__quarter": [
            _("q___quarter"),
        ],
        "__time": [
            _("q___time"),
        ],
        "__hour": [
            _("q___hour"),
        ],
        "__minute": [
            _("q___minute"),
        ],
        "__second": [
            _("q___second"),
        ],
        "__isnull": [
            _("q___isnull"),
        ],
        "not": [
            _("q_not"),
        ],
        "and": [
            _("q_and"),
        ],
        "or": [
            _("q_or"),
        ],
        "(": [
            _("q_("),
        ],
        ")": [
            _("q_)"),
        ],
    }
    qfield_trans = {}
    for key, values in qfield_tran_values.items():
        for value in values:
            value = str(value)
            if not value in qfield_trans:
                qfield_trans[value] = key
        if not key in qfield_trans:
            qfield_trans[key] = key
    qfield_trans = dict(
        sorted(qfield_trans.items(), key=lambda kv: len(kv[0]), reverse=True)
    )
    return qfield_trans


class QParser:

    def __init__(self, model):
        self.pos = 0
        self.model = model
        self.error = None
        self.left_paren = "("
        self.right_paren = ")"
        self.or_opr = " or "
        self.and_opr = " and "
        self.not_opr = "not "

        self._verbosename_field_map = None
        self._boolean_tran_map = None
        self._date_prefix_trans = None
        self._field_lookup_trans = None
        pass

    @property
    def field_lookup_trans(self):
        if not self._field_lookup_trans:
            self._field_lookup_trans = get_field_lookup_trans()
            pass
        return self._field_lookup_trans

    @property
    def verbosename_field_map(self):
        if not self._verbosename_field_map:
            self._verbosename_field_map = (
                get_model_verbosename_field_map(self.model)
                if self.model
                else None
            )
            pass
        return self._verbosename_field_map

    @property
    def boolean_tran_map(self):
        if not self._boolean_tran_map:
            self._boolean_tran_map = {
                "true": True,
                "false": False,
                "yes": True,
                "no": False,
                "right": True,
                "wrong": False,
                _("q_true"): True,
                _("q_false"): False,
                _("q_yes"): True,
                _("q_no"): False,
                _("q_right"): True,
                _("q_wrong"): False,
            }
            pass
        return self._boolean_tran_map

    @property
    def date_prefix_trans(self):
        if not self._date_prefix_trans:
            self._date_prefix_trans = [
                "q_date_",
                "_date_",
                _("q_date_"),
                _("_date_"),
            ]
        return self._date_prefix_trans

    def clean_field(self, field):
        _field = field
        for v, l in self.field_lookup_trans.items():
            if v in _field:
                _field = _field.replace(v, l)
            pass
        for v, f in self.verbosename_field_map.items():
            if v in _field:
                _field = _field.replace(v, f)
                break
        field = _field
        return field

    def clean_value(self, value):
        _values = value.split()
        values = []
        for _value in _values:
            is_boolean = False
            is_date = False
            is_int = False
            is_float = False
            for t, b in self.boolean_tran_map.items():
                if t == _value:
                    _value = _value.replace(t, b)
                    is_boolean = True
                    break
                pass
            if not is_boolean:
                for date_prefix in self.date_prefix_trans:
                    if _value.startswith(date_prefix):
                        _value = _value.removeprefix(date_prefix)
                        _value = parse_date(_value)
                        is_date = True
                        break
                    pass
                pass
            if not is_date:
                if _value.lstrip("-").isdigit():
                    is_int = True
                    _value = int(_value)
                    pass
            if not is_int:
                if (
                    _value.count(".") == 1
                    and _value.lstrip("-").replace(".", "").isdigit()
                ):
                    is_float = True
                    _value = float(_value)
                    pass
            if is_boolean or is_date or is_int or is_float:
                values.append(_value)

        value = values if values else value
        return value

    def parse_paren(self, value):
        value = value.strip()
        parem_count = 1
        for i, c in enumerate(value[1:]):
            i += 1
            if c == self.left_paren:
                parem_count += 1
            elif c == self.right_paren:
                parem_count -= 1
            else:
                pass
            if parem_count == 0:
                _value = value[1:i]
                _rem_value = value[i + 1 :]
                result = self.parse(_value)
                if _rem_value.startswith(self.or_opr):
                    _rem_value = _rem_value.removeprefix(self.or_opr)
                    result = result | self.parse(_rem_value)
                elif _rem_value.startswith(self.and_opr):
                    _rem_value = _rem_value.removeprefix(self.and_opr)
                    result = result & self.parse(_rem_value)
                else:
                    pass
                result = Q(result)
                return i, result
            pass
        pass

    def parse_or_and(self, result, rem_value):
        _rem_value = rem_value.strip()
        if _rem_value.startswith(self.or_opr):
            _rem_value = _rem_value.removeprefix(self.or_opr)
            result = result | self.parse(_rem_value)
        elif _rem_value.startswith(self.and_opr):
            _rem_value = _rem_value.removeprefix(self.and_opr)
            result = result & self.parse(_rem_value)
        return result

    def parse(self, value):
        value = value.strip()
        if value.startswith(self.left_paren):
            i, result = self.parse_paren(value)
            return result
        elif value.startswith(self.not_opr):
            _value = value.removeprefix(self.not_opr).strip()
            result = None
            _index = None
            if _value.startswith(self.left_paren):
                i, result = self.parse_paren(_value)
                result = ~result
                _index = i + 1
                _index += len(self.not_opr) + 1
                pass
            else:
                _value = value.split(self.or_opr)[0]
                _value = _value.split(self.and_opr)[0]
                _index = len(_value)
                _value = _value[len(self.not_opr) :]
                _value = _value.strip()
                _field, _value = _value.split("=")
                _field = _field.strip()
                _field = self.clean_field(_field)
                _value = _value.strip()
                _value = self.clean_value(_value)
                result = ~Q(**{_field: _value})
                pass
            _rem_value = value[_index:]
            result = self.parse_or_and(result, _rem_value)
            return result
        else:
            _value = value.split(self.or_opr)[0]
            _value = _value.split(self.and_opr)[0]
            _index = len(_value)
            _value = _value.strip()
            _field, _value = _value.split("=")
            _field = _field.strip()
            _field = self.clean_field(_field)
            _value = _value.strip()
            _value = self.clean_value(_value)
            result = Q(**{_field: _value})
            _rem_value = value[_index:]
            result = self.parse_or_and(result, _rem_value)
            return result


def parse_q(value, model):
    value = re.sub(r"\s+", " ", value)
    value = QParser(model).parse(value)
    return value


# The end.
