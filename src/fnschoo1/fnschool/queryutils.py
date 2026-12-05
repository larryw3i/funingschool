import re
from typing import Optional, Tuple

from dateutils import parse_date
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from .modelutils import get_all_model_qfields, get_model_fields


def get_qfield_reans():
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


class QLexer:

    _RULES = [
        (re.compile(r"\s+"), None),
        (re.compile(r"\("), "LPAREN"),
        (re.compile(r"\)"), "RPAREN"),
        (re.compile(r"AND(?=\s|\(|\))"), "OP"),
        (re.compile(r"OR(?=\s|\(|\))"), "OP"),
        (re.compile(r"NOT(?=\s|\(|\))"), "OP"),
        (re.compile(r"and(?=\s|\(|\))"), "OP"),
        (re.compile(r"or(?=\s|\(|\))"), "OP"),
        (re.compile(r"not(?=\s|\(|\))"), "OP"),
        (re.compile(r"[\w\u4e00-\u9fff]+(?:__[\w]+)*="), "FIELD"),
        (re.compile(r'"[^"]*"'), "VALUE"),
        (re.compile(r"'[^']*'"), "VALUE"),
        (re.compile(r"-?\d+\.?\d*"), "VALUE"),
        (re.compile(r"\S+"), "VALUE"),
    ]

    def __init__(self, text):
        self.text = text
        self.pos = 0
        self.tokens = []
        self.error = None
        self.qfield_reans = get_qfield_reans()

        self._untrans()
        self._tokenize()

    def _untrans(self):
        for tran, original in self.qfield_reans.items():
            tran = str(tran)
            if tran in self.text:
                self.text = self.text.replace(tran, original)

    def _tokenize(self):
        while self.pos < len(self.text):
            matched = False
            for regex, token_type in self._RULES:
                m = regex.match(self.text, self.pos)
                if m:
                    if token_type:
                        self.tokens.append((token_type, m.group()))
                    self.pos = m.end()
                    matched = True
                    break
            if not matched:
                self.error = _(
                    "Encountering characters that cannot be matched, position {0}:{1}"
                ).format(self.pos, self.text[self.pos])
                return


class QParser:

    def __init__(self, tokens, model):
        self.tokens = tokens
        self.pos = 0
        self.model = model
        self.error = None
        self._qfields = None
        self._qboolean_trans = None
        self._qdate_prefix_trans = None

    @property
    def qfields(self):
        if not self._qfields:
            self._qfields = (
                get_all_model_qfields(self.model) if self.model else None
            )
        return self._qfields

    @property
    def qboolean_trans(self):
        if not self._qboolean_trans:
            self._qboolean_trans = {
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
        return self._qboolean_trans

    def qdate_prefix_trans(self):
        if not self._qdate_prefix_trans:
            self._qdate_prefix_trans = [
                "q_date_",
                "_date_",
                _("q_date_"),
                _("_date_"),
            ]
        return self._qdate_prefix_trans

    def get(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def get_and_next(self, expected_type=None):
        token = self.get()
        if not token:
            self.error = _("The expression ended unexpectedly.")
            return None
        if expected_type and token[0] != expected_type:
            self.error = _(
                "Expected expression type is {0}, but {1} ({2}) got."
            ).format(expected_type, token[0], token[1])
            return None
        self.pos += 1
        return token

    def parse(self) -> Optional[Q]:
        result = self._parse_or()
        if self.error:
            return None
        if self.get():
            self.error = _("There is extra content after the expression ends.")
            return None
        return result

    def _parse_or(self) -> Optional[Q]:
        left = self._parse_and()
        if self.error:
            return None
        while (
            self.get()
            and self.get()[0] == "OP"
            and self.get()[1].upper() == "OR"
        ):
            self.get_and_next()
            right = self._parse_and()
            if self.error:
                return None
            left = left | right
        return left

    def _parse_and(self) -> Optional[Q]:
        left = self._parse_not()
        if self.error:
            return None
        while (
            self.get()
            and self.get()[0] == "OP"
            and self.get()[1].upper() == "AND"
        ):
            self.get_and_next()
            right = self._parse_not()
            if self.error:
                return None
            left = left & right
        return left

    def _parse_not(self) -> Optional[Q]:
        if (
            self.get()
            and self.get()[0] == "OP"
            and self.get()[1].upper() == "NOT"
        ):
            self.get_and_next()
            q = self._parse()
            if self.error:
                return None
            return ~q
        return self._parse()

    def _parse(self) -> Optional[Q]:
        token = self.get()
        if not token:
            self.error = _("The expression ended unexpectedly.")
            return None

        if token[0] == "LPAREN":
            self.get_and_next("LPAREN")
            q = self._parse_or()
            if self.error:
                return None
            self.get_and_next("RPAREN")
            if self.error:
                return None
            return q

        if token[0] == "FIELD":
            field_token = self.get_and_next("FIELD")
            if self.error:
                return None
            field_expr = field_token[1].rstrip("=")
            if self.qfields:
                for verbose_name_path, field_path in self.qfields:
                    if verbose_name_path in field_expr:
                        field_expr = field_expr.replace(
                            verbose_name_path, field_path
                        )

            value_token = self.get_and_next("VALUE")
            if self.error:
                return None
            raw_value = value_token[1]

            if (raw_value.startswith('"') and raw_value.endswith('"')) or (
                raw_value.startswith("'") and raw_value.endswith("'")
            ):
                raw_value = raw_value[1:-1]

            NUMERIC_LOOKUPS = ("__gt", "__gte", "__lt", "__lte")

            if field_expr.endswith("__in"):
                values = [raw_value]
                while self.get() and self.get()[0] == "VALUE":
                    next_val = self.get_and_next("VALUE")
                    if next_val:
                        v = next_val[1]
                        if (v.startswith('"') and v.endswith('"')) or (
                            v.startswith("'") and v.endswith("'")
                        ):
                            v = v[1:-1]
                        if any(
                            [v.startswith(t) for t in self.qdate_prefix_trans]
                        ):
                            for t in self.qdate_prefix_trans:
                                if v.startswith(t):
                                    v = v.lstrip(t)
                                    v = parse_date(v)
                                    break
                        values.append(v)
                parsed_value = values
                pass

            elif field_expr.endswith("__range"):
                parts = re.split(r"[,\s]+", raw_value.strip())
                parts = [v for v in parts if v]
                if len(parts) != 2:
                    self.error = _(
                        "__range requires exactly two values separated by comma or space."
                    )
                    return None
                for t in self.qdate_prefix_trans:
                    if all([p.startswith(t) for p in parts]):
                        parts = [parse_date(p) for p in parts]
                        pass
                    pass
                parsed_value = parts
                pass

            elif any(
                [raw_value.startswith(t) for t in self.qdate_prefix_trans]
            ):
                for t in self.qdate_prefix_trans:
                    if raw_value.startswith(t):
                        raw_value = raw_value.lstrip(t)
                        parsed_value = parse_date(raw_value)
                        break
                    pass
                pass
            elif raw_value in self.qboolean_trans.keys():
                for k, v in self.qboolean_trans.items():
                    if raw_value == k:
                        parsed_value = v
                        break
                    pass
                pass

            elif any(field_expr.endswith(num_lk) for num_lk in NUMERIC_LOOKUPS):
                stripped = raw_value.strip()
                if stripped.lstrip("-").isdigit():
                    parsed_value = int(stripped)
                    pass
                elif (
                    stripped.count(".") == 1
                    and stripped.lstrip("-").replace(".", "").isdigit()
                ):
                    parsed_value = float(stripped)
                    pass
                else:
                    parsed_value = stripped
                    pass
                pass

            elif field_expr.endswith("__isnull"):
                parsed_value = raw_value.strip().lower() in [
                    v for k, v in self.qboolean_trans.items() if v
                ]
                pass
            elif field_expr.endswith("__regex") or field_expr.endswith(
                "__iregex"
            ):
                parsed_value = raw_value
                pass
            else:
                parsed_value = raw_value
                pass

            return Q(**{field_expr: parsed_value})

        self.error = _("Unexpected token: {0} .").format(token[1])
        return None


def parse_q(query_string, model=None):
    if not query_string or not query_string.strip():
        return Q(), None

    _query_string = ""
    _last_index = 0
    quote_count = 0

    lexer = QLexer(query_string)
    if lexer.error:
        return None, lexer.error
    parser = QParser(lexer.tokens, model)
    q = parser.parse()
    if parser.error:
        return None, parser.error

    return q, None


# The end.
