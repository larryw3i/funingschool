import io
import re
import uuid
from datetime import date, datetime, timedelta
from decimal import (
    ROUND_DOWN,
    ROUND_FLOOR,
    ROUND_HALF_UP,
    Decimal,
    getcontext,
    localcontext,
)
from pathlib import Path


def get_model_fields(model):
    model_fields = [
        {"name": f.name, "verbose_name": f.verbose_name}
        for f in model._meta.get_fields()
        if hasattr(f, "verbose_name") and f.verbose_name
    ]
    model_fields.append({"name": "", "verbose_name": ""})

    return model_fields


# The end.
