"""Shared SQL helpers.

Pure SQL utilities only — do not import any app models here,
otherwise you risk circular imports.
"""

from __future__ import annotations

import re
from typing import Any

from django.db import connection, models
from django.utils.translation import activate, get_language
from django.utils.translation import gettext_lazy as _


def get_sql_trans(request=None):
    if request:
        lang_cp = get_language()
        activate(request.LANGUAGE_CODE)
    sql_trans = {
        "SELECT": [_("sql_SELECT")],
        "FROM": [_("sql_FROM"), _("sql_FROM_DELETE")],
        "WHERE": [_("sql_WHERE")],
        "AS": [_("sql_AS")],
        "DISTINCT": [_("sql_DISTINCT")],
        "ALL": [_("sql_ALL")],
        "LIMIT": [_("sql_LIMIT")],
        "OFFSET": [_("sql_OFFSET")],
        "JOIN": [_("sql_JOIN")],
        "LEFT": [_("sql_LEFT")],
        "RIGHT": [_("sql_RIGHT")],
        "INNER": [_("sql_INNER")],
        "OUTER": [_("sql_OUTER")],
        "ON": [_("sql_ON")],
        "USING": [_("sql_USING")],
        "AND": [_("sql_AND"), _("sql_AND_BETWEEN")],
        "OR": [_("sql_OR")],
        "NOT": [_("sql_NOT")],
        "IN": [_("sql_IN")],
        "BETWEEN": [_("sql_BETWEEN")],
        "LIKE": [_("sql_LIKE")],
        "IS": [_("sql_IS")],
        "NULL": [_("sql_NULL")],
        "EXISTS": [_("sql_EXISTS")],
        "ANY": [_("sql_ANY")],
        "SOME": [_("sql_SOME")],
        "ORDER": [_("sql_ORDER")],
        "BY": [_("sql_BY")],
        "ASC": [_("sql_ASC")],
        "DESC": [_("sql_DESC")],
        "GROUP": [_("sql_GROUP")],
        "HAVING": [_("sql_HAVING")],
        "COUNT": [_("sql_COUNT")],
        "SUM": [_("sql_SUM")],
        "AVG": [_("sql_AVG")],
        "MIN": [_("sql_MIN")],
        "MAX": [_("sql_MAX")],
        "UNION": [_("sql_UNION")],
        "INTERSECT": [_("sql_INTERSECT")],
        "EXCEPT": [_("sql_EXCEPT")],
        "INSERT": [_("sql_INSERT")],
        "INTO": [_("sql_INTO")],
        "VALUES": [_("sql_VALUES")],
        "UPDATE": [_("sql_UPDATE")],
        "SET": [_("sql_SET")],
        "DELETE": [_("sql_DELETE")],
        "CREATE": [_("sql_CREATE")],
        "TABLE": [_("sql_TABLE")],
        "ALTER": [_("sql_ALTER")],
        "DROP": [_("sql_DROP")],
        "ADD": [_("sql_ADD")],
        "COLUMN": [_("sql_COLUMN")],
        "RENAME": [_("sql_RENAME")],
        "INDEX": [_("sql_INDEX")],
        "FOREIGN": [_("sql_FOREIGN")],
        "ADD CONSTRAINT": [_("sql_ADD_CONSTRAINT")],
        "CONSTRAINT": [_("sql_CONSTRAINT")],
        "PRIMARY": [_("sql_PRIMARY")],
        "PRIMARY KEY": [_("sql_PRIMARY_KEY")],
        "FOREIGN KEY": [_("sql_FOREIGN_KEY")],
        "FOREIGN": [_("sql_FOREIGN")],
        "KEY": [_("sql_KEY")],
        "REFERENCES": [_("sql_REFERENCES")],
        "UNIQUE": [_("sql_UNIQUE")],
        "CHECK": [_("sql_CHECK")],
        "DEFAULT": [_("sql_DEFAULT")],
        "ON DELETE CASCADE": [_("sql_ON_DELETE_CASCADE")],
        "ON UPDATE CASCADE": [_("sql_ON_UPDATE_CASCADE")],
        "CASCADE": [_("sql_CASCADE")],
        "INTEGER": [_("sql_INTEGER")],
        "TEXT": [_("sql_TEXT")],
        "REAL": [_("sql_REAL")],
        "BLOB": [_("sql_BLOB")],
        "NUMERIC": [_("sql_NUMERIC")],
        "BOOLEAN": [_("sql_BOOLEAN")],
        "DATE": [_("sql_DATE")],
        "TIME": [_("sql_TIME")],
        "TIMESTAMP": [_("sql_TIMESTAMP")],
        "VARCHAR": [_("sql_VARCHAR")],
        "CHAR": [_("sql_CHAR")],
        "DECIMAL": [_("sql_DECIMAL")],
        "BEGIN": [_("sql_BEGIN")],
        "COMMIT": [_("sql_COMMIT")],
        "ROLLBACK TO SAVEPOINT": [_("sql_ROLLBACK_TO_SAVEPOINT")],
        "ROLLBACK": [_("sql_ROLLBACK")],
        "SAVEPOINT": [_("sql_SAVEPOINT")],
        "TRANSACTION": [_("sql_TRANSACTION")],
        "CASE": [_("sql_CASE")],
        "WHEN": [_("sql_WHEN")],
        "THEN": [_("sql_THEN")],
        "ELSE": [_("sql_ELSE")],
        "END": [_("sql_END")],
        "CAST": [_("sql_CAST")],
        "COALESCE": [_("sql_COALESCE")],
        "IFNULL": [_("sql_IFNULL")],
        "NULLIF": [_("sql_NULLIF")],
        "WITH": [_("sql_WITH")],
        "RECURSIVE": [_("sql_RECURSIVE")],
        "REPLACE": [_("sql_REPLACE")],
        "TRIGGER": [_("sql_TRIGGER")],
        "VIEW": [_("sql_VIEW")],
        "TEMPORARY": [_("sql_TEMPORARY")],
        "AUTOINCREMENT": [_("sql_AUTOINCREMENT")],
        "ROWID": [_("sql_ROWID")],
        "+": [_("sql_PLUS")],
        "-": [_("sql_MINUS")],
        "*": [_("sql_MUL")],
        "/": [_("sql_DIV")],
        "=": [_("sql_EQ")],
        "<": [_("sql_LT")],
        ">": [_("sql_GT")],
        "<=": [_("sql_LE")],
        ">=": [_("sql_GE")],
        "!=": [_("sql_NE")],
        "<>": [_("sql_NE_ALT")],
        "%": [_("sql_MOD")],
        "(": [_("sql_LPAREN"), _("sql_LPAREN_00")],
        ")": [_("sql_RPAREN"), _("sql_RPAREN_00")],
        ",": [_("sql_COMMA"), _("sql_COMMA_00")],
        ";": [_("sql_SEMICOLON"), _("sql_SEMICOLON_00")],
        ".": [_("sql_DOT"), _("sql_DOT_00")],
    }
    _sql_trans = {}
    for key, translations in sql_trans.items():
        for t in translations:
            t = str(t).upper()
            if not t in _sql_trans:
                _sql_trans[t] = key
    sql_trans = _sql_trans
    if request:
        activate(lang_cp)
    return sql_trans


DANGEROUS_KEYWORDS: frozenset[str] = frozenset(
    {
        "SELECT",
        "DROP",
        "ALTER",
        "TRUNCATE",
        "CREATE",
        "RENAME",
        "DELETE",
        "UPDATE",
        "INSERT",
        "REPLACE",
        "GRANT",
        "REVOKE",
        "ATTACH",
        "DETACH",
        "EXEC",
        "EXECUTE",
        "CALL",
        "PRAGMA",
        "VACUUM",
        "REINDEX",
    }
)


def _get_verbose_to_field_dict(model: type[models.Model]) -> dict[str, str]:
    """Build a mapping of verbose_name.upper() -> field.name."""
    verbose_to_field_dict = {}
    for field in model._meta.get_fields():
        if hasattr(field, "verbose_name"):
            verbose_name =  str(field.verbose_name).strip().upper()
            if verbose_name in DANGEROUS_KEYWORDS:
                continue
            key = verbose_name
            verbose_to_field_dict[key] = field.name
    return verbose_to_field_dict


def _add_spaces_to_dot(text: str) -> str:
    result = re.sub(
        r"(?<=[^\s\d])\.(?=[^\s])|(?<=[^\s])\.(?=[^\s\d])", " . ", text
    )
    result = re.sub(r" +", " ", result)
    return result.strip()


def untrans_sql(translated_sql, request=None, model=None):
    if not translated_sql or not translated_sql.strip():
        return None
    translated_sql = _add_spaces_to_dot(translated_sql)
    sql_parts = [p.strip() for p in translated_sql.split() if p.strip()]
    if not sql_parts:
        return None

    verbose_to_field_dict = (
        _get_verbose_to_field_dict(model) if model is not None else {}
    )

    sql_trans = get_sql_trans(request)
    for kw in DANGEROUS_KEYWORDS:
        sql_trans.pop(kw, None)

    untranslated_words: list[str] = []
    query_values: list[str] = []

    for part in sql_parts:
        upper = part.upper()

        # 1. Keyword: expand to every translation registered for it
        if upper in sql_trans:
            untranslated_words.append(sql_trans[upper])
            continue

        # 2. Model field resolved from its verbose_name
        if upper in verbose_to_field_dict:
            untranslated_words.append(verbose_to_field_dict[upper])
            continue

        # 3. Literal value: parameterize it and keep the original text
        untranslated_words.append("%s")
        query_values.append(part)
    untranslated_words
    untranslated_sql = " ".join(untranslated_words)
    untranslated_sql = untranslated_sql.replace(" . ", ".")
    return (untranslated_sql, query_values)


# The end.
