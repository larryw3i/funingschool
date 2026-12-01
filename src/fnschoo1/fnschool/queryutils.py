import re
from typing import Optional, Tuple

from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from .modelutils import get_model_fields


def get_q_quote_trans():
    return ['"', "'"] + str(_("q_'")).split()


def get_q_trans():
    q_tran_values = {
        "__exact": [
            _("q__exact"),
        ],
        "__iexact": [
            _("q__iexact"),
        ],
        "__contains": [
            _("q__contains"),
        ],
        "__icontains": [
            _("q__icontains"),
        ],
        "__startswith": [
            _("q__startswith"),
        ],
        "__istartswith": [
            _("q__istartswith"),
        ],
        "__endswith": [
            _("q__endswith"),
        ],
        "__iendswith": [
            _("q__iendswith"),
        ],
        "__regex": [
            _("q__regex"),
        ],
        "__iregex": [
            _("q__iregex"),
        ],
        "__gt": [
            _("q__gt"),
        ],
        "__gte": [
            _("q__gte"),
        ],
        "__lt": [
            _("q__lt"),
        ],
        "__lte": [
            _("q__lte"),
        ],
        "__range": [
            _("q__range"),
        ],
        "__in": [
            _("q__in"),
        ],
        "__date": [
            _("q__date"),
        ],
        "__year": [
            _("q__year"),
        ],
        "__month": [
            _("q__month"),
        ],
        "__day": [
            _("q__day"),
        ],
        "__week": [
            _("q__week"),
        ],
        "__week_day": [
            _("q__week_day"),
        ],
        "__quarter": [
            _("q__quarter"),
        ],
        "__time": [
            _("q__time"),
        ],
        "__hour": [
            _("q__hour"),
        ],
        "__minute": [
            _("q__minute"),
        ],
        "__second": [
            _("q__second"),
        ],
        "__isnull": [
            _("q__isnull"),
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
        "'": get_q_quote_trans(),
    }
    q_trans = {}
    for key, values in q_tran_values.items():
        for value in values:
            value = str(value)
            if not value in q_trans:
                q_trans[value] = key
        if not key in q_trans:
            q_trans[key] = key
    q_trans = dict(
        sorted(q_trans.items(), key=lambda kv: len(kv[0]), reverse=True)
    )
    return q_trans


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
    ]

    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.tokens = []
        self.error = None
        self._tokenize()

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

    def __init__(self, tokens, model=None):
        self.tokens = tokens
        self.pos = 0
        self.fields = get_model_fields(model) if model else None
        if self.fields:
            self.fields = sorted(
                self.fields,
                key=lambda f: len(str(f["verbose_name"])),
                reverse=True,
            )
        self.error = None

    def peek(self) -> Optional[Tuple[str, str]]:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def consume(self, expected_type: str = None) -> Optional[Tuple[str, str]]:
        token = self.peek()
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
        if self.peek():
            self.error = _("There is extra content after the expression ends.")
            return None
        return result

    def _parse_or(self) -> Optional[Q]:
        left = self._parse_and()
        if self.error:
            return None
        while (
            self.peek()
            and self.peek()[0] == "OP"
            and self.peek()[1].upper() == "OR"
        ):
            self.consume()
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
            self.peek()
            and self.peek()[0] == "OP"
            and self.peek()[1].upper() == "AND"
        ):
            self.consume()
            right = self._parse_not()
            if self.error:
                return None
            left = left & right
        return left

    def _parse_not(self) -> Optional[Q]:
        if (
            self.peek()
            and self.peek()[0] == "OP"
            and self.peek()[1].upper() == "NOT"
        ):
            self.consume()
            q = self._parse_primary()
            if self.error:
                return None
            return ~q
        return self._parse_primary()

    def _parse_primary(self) -> Optional[Q]:
        token = self.peek()
        if not token:
            self.error = _("The expression ended unexpectedly.")
            return None

        if token[0] == "LPAREN":
            self.consume("LPAREN")
            q = self._parse_or()
            if self.error:
                return None
            self.consume("RPAREN")
            if self.error:
                return None
            return q

        if token[0] == "FIELD":
            field_token = self.consume("FIELD")
            if self.error:
                return None
            field_expr = field_token[1].rstrip("=")
            if self.fields:

                for field in self.fields:
                    if str(field["verbose_name"]) in field_expr:
                        field_expr = field_expr.replace(
                            str(field["verbose_name"]), str(field["name"])
                        )

            value_token = self.consume("VALUE")
            if self.error:
                return None
            raw_value = value_token[1]

            if (raw_value.startswith('"') and raw_value.endswith('"')) or (
                raw_value.startswith("'") and raw_value.endswith("'")
            ):
                raw_value = raw_value[1:-1]

            # Handle special lookups
            if field_expr.endswith("__in"):
                parsed_value = re.split(r"[,\s]+", raw_value.strip())
                parsed_value = [v for v in parsed_value if v]
            elif field_expr.endswith("__range"):
                parts = re.split(r"[,\s]+", raw_value.strip())
                parts = [v for v in parts if v]
                if len(parts) != 2:
                    self.error = _(
                        "__range requires exactly two values separated by comma or space."
                    )
                    return None
                parsed_value = parts
            elif field_expr.endswith("__isnull"):
                parsed_value = raw_value.strip().lower() in ("true", "1", "yes")
            elif field_expr.endswith("__regex") or field_expr.endswith(
                "__iregex"
            ):
                parsed_value = raw_value
            else:
                # Numeric conversion only for numeric lookups
                NUMERIC_LOOKUPS = ("__gt", "__gte", "__lt", "__lte")
                need_number = any(
                    field_expr.endswith(lk) for lk in NUMERIC_LOOKUPS
                )
                if need_number:
                    stripped = raw_value.strip()
                    if stripped.lstrip("-").isdigit():
                        parsed_value = int(stripped)
                    elif (
                        stripped.count(".") == 1
                        and stripped.lstrip("-").replace(".", "").isdigit()
                    ):
                        parsed_value = float(stripped)
                    else:
                        parsed_value = stripped
                else:
                    parsed_value = raw_value

            return Q(**{field_expr: parsed_value})

        self.error = _("Unexpected token: {0} .").format(token[1])
        return None


def parse_q(query_string, model=None):
    if not query_string or not query_string.strip():
        return Q(), None

    _query_string = ""
    _last_index = 0
    quote_count = 0
    q_trans = get_q_trans()
    q_quote_trans = get_q_quote_trans()

    if sum(1 for c in query_string if c in q_quote_trans) % 2 == 1:
        query_string += q_quote_trans[0]

    for i, c in enumerate(query_string):
        if c in q_quote_trans:
            if quote_count % 2 == 0:
                split_query_string = query_string[_last_index:i]
                for tran, original in q_trans.items():
                    tran = str(tran)
                    split_query_string = split_query_string.replace(
                        tran, original
                    )
                _query_string += split_query_string
                _last_index = i + 1
            else:
                _query_string += '"' + query_string[_last_index:i] + '"'
                _last_index = i + 1

            quote_count += 1
    _last_index = 0
    quote_count = 0
    query_string = _query_string

    lexer = QLexer(query_string)
    if lexer.error:
        return None, lexer.error

    parser = QParser(lexer.tokens, model)
    q = parser.parse()
    if parser.error:
        return None, parser.error

    return q, None


# The end.
