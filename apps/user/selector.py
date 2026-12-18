from django.apps import apps
from django.conf import settings

from apps.user.models import UserProfile
from services.custom_errors import ValidationError


def select_user_by_email(email):
    return apps.get_model(settings.AUTH_USER_MODEL).objects.filter(email=email).first()


def select_profile_by_email(email):
    user = select_user_by_email(email)
    if not user:
        return None
    return UserProfile.objects.filter(user=user).first()


def select_profile_by_user(user):
    return UserProfile.objects.filter(user=user).first()
