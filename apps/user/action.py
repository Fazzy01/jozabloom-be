from django.apps import apps
from django.conf import settings

from apps.user.models import UserProfile
from services.utils.utility import db_code_generator


def create_user(data):
    username = db_code_generator("user.UserProfile", field="code")
    return apps.get_model(settings.AUTH_USER_MODEL).objects.create_user(
        username=username,
        email=data.get("email"),
        password=data.get("password"),
    )


def update_user(user, data):
    for key, value in data.items():
        setattr(user, key, value)
    user.save()
    return user


def update_user_password(user, password: str):
    user.set_password(password)
    user.save(update_fields=["password"])
    return user


def create_user_profile(data):
    return UserProfile.objects.create(**data)


def update_user_profile(profile, data):
    for key, value in data.items():
        setattr(profile, key, value)
    profile.save()
    return profile


def delete_user_profile(profile):
    profile.delete()
