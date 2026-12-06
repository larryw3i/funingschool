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
    elif 7 <= len(value) <= 8:
        values = (value[:4], value[4:6], value[6:8])
    elif 5 <= len(value) <= 6:
        values = (value[:4], value[4:6], 1)
    elif len(value) == 4:
        values = (value[:4], 1, 1)
    else:
        values = [year, month, day]

    if len(values) == 3:
        year, month, day = int(values[0]), int(values[1]), int(values[2])
    elif len(values) == 2:
        year, month = int(values[0]), int(values[1])
    elif len(values) == 1:
        year = int(values[0])
    else:
        pass

    if month > 12:
        month = 12
    if month < 1:
        month = 1
    max_day = calendar.monthrange(year, month)[1]
    if day > max_day:
        day = max_day
    parsed_date = date(year, month, day)
    return parsed_date


# The end.
