from datetime import datetime, timedelta

import pytz
from django.conf import settings
from django.utils.timezone import make_aware
from rest_framework_simplejwt.tokens import RefreshToken

from apps.identity.models import AuthToken
from apps.user.enums import UserRoleEnum
from apps.user.models import UserProfile
from services.utils.utility import db_code_generator


def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


def create_auth_token(user, auth_type, length=6, ttl_minutes=15):
    payload = {
        "user": user,
        "type": auth_type,
        "token": db_code_generator("identity.AuthToken", "token", length),
        "expiry": make_aware(datetime.now(), timezone=pytz.timezone(settings.TIME_ZONE))
        + timedelta(minutes=ttl_minutes),
    }
    return AuthToken.objects.create(**payload)


def delete_auth_token(queryset):
    if hasattr(queryset, "delete"):
        queryset.delete()


def create_update_superuser_profile(user):
    return UserProfile.objects.get_or_create(
        user=user,
        defaults={
            "email": user.email,
            "is_email_verified": True,
            "role": UserRoleEnum.SUPER_ADMIN,
        },
    )
