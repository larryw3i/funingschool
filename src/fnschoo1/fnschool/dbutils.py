"""Shared SQL helpers.

Pure SQL utilities only — do not import any app models here,
otherwise you risk circular imports.
"""

from __future__ import annotations

import re
from typing import Any

from django.db import connection, models
from django.utils.translation import gettext as _

sql_trans: dict[str, list[str]] = {
    "SELECT": [_("sql_SELECT")],
    "FROM": [_("sql_FROM")],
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
    "CONSTRAINT": [_("sql_CONSTRAINT")],
    "PRIMARY": [_("sql_PRIMARY")],
    "KEY": [_("sql_KEY")],
    "FOREIGN": [_("sql_FOREIGN")],
    "REFERENCES": [_("sql_REFERENCES")],
    "UNIQUE": [_("sql_UNIQUE")],
    "CHECK": [_("sql_CHECK")],
    "DEFAULT": [_("sql_DEFAULT")],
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
}


DANGEROUS_KEYWORDS: frozenset[str] = frozenset(
    {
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

for kw in DANGEROUS_KEYWORDS:
    sql_trans.pop(kw, None)


def _get_verbose_to_field_dict(model: type[models.Model]) -> dict[str, str]:
    """Build a mapping of verbose_name.upper() -> field.name."""
    verbose_to_field_dict = {}
    for field in model._meta.get_fields():
        if hasattr(field, "verbose_name"):
            key = str(field.verbose_name).strip().upper()
            verbose_to_field_dict[key] = field.name
    return verbose_to_field_dict


def untrans_sql(
    translated_sql: str,
    model: type[models.Model] | None = None,
) -> tuple[str, list[str]] | None:
    if not translated_sql or not translated_sql.strip():
        return None

    sql_parts = [p.strip() for p in translated_sql.split() if p.strip()]
    if not sql_parts:
        return None

    verbose_to_field_dict = (
        _get_verbose_to_field_dict(model) if model is not None else {}
    )

    untranslated_words: list[str] = []
    query_values: list[str] = []

    for part in sql_parts:
        upper = part.upper()

        # 1. Keyword: expand to every translation registered for it
        sql_trans_matched = False
        for keyword, translations in sql_trans.items():
            translations = [t.upper() for t in translations]
            if upper in translations:
                untranslated_words.append(keyword)
                sql_trans_matched = True
                break

        if sql_trans_matched:
            continue

        # 2. Model field resolved from its verbose_name
        if upper in verbose_to_field_dict:
            untranslated_words.append(verbose_to_field_dict[upper])
            continue

        # 3. Literal value: parameterize it and keep the original text
        untranslated_words.append("%s")
        query_values.append(part)

    return (" ".join(untranslated_words), query_values)


# The end.
