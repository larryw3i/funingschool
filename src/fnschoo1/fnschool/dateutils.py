import calendar
import os
import sys
from datetime import date, datetime, timedelta


def parse_date(value):
    year, month, day = 2026, 1, 1
    if "/" in value:
        values = value.split("/")
    elif "-" in value:
        values = value.split("-")
    elif "." in value:
        values = value.split(".")
    elif len(value) == 8:
        values = (value[:4], value[4:6], value[6:8])
    elif len(value) == 6:
        values = (value[:4], value[4:6], 1)
    elif len(value) == 4:
        values = (value[:4], 1, 1)
    else:
        return None

    if len(values) == 3:
        year, month, day = int(value[0]), int(value[1]), int(value[2])
    elif len(values) == 2:
        year, month = int(value[0]), int(value[1])
    elif len(values) == 1:
        year = int(value[0])
    else:
        return None

    if month > 12:
        month = 12
    max_day = calendar.monthrange(year, month)[1]
    if day > max_day:
        day = max_day
    parsed_date = date(year, month, day)
    return parsed_date


# The end.
