from datetime import datetime

import pytz
from django.apps import apps
from django.conf import settings
from django.utils.crypto import get_random_string
from django.utils.timezone import make_aware


def unique_number_generator(model, field, length=6, allowed_chars="0123456789"):
    unique = get_random_string(length=length, allowed_chars=allowed_chars)
    kwargs = {field: unique}
    qs_exists = model.objects.filter(**kwargs).exists()
    if qs_exists:
        return unique_number_generator(model, field, length)
    return unique


def db_code_generator(
    model_name,
    field="code",
    length=10,
    allowed_chars="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
    prefix=None,
):
    model = apps.get_model(model_name)
    unique = get_random_string(length=length, allowed_chars=allowed_chars)
    if prefix:
        unique = f"{prefix}{unique}"
    kwargs = {field: unique}
    qs_exists = model.objects.filter(**kwargs).exists()
    if qs_exists:
        return db_code_generator(model_name, field, length, allowed_chars, prefix)
    return unique


def get_today_date():
    dt = make_aware(datetime.now(), timezone=pytz.timezone(settings.TIME_ZONE))
    return dt
