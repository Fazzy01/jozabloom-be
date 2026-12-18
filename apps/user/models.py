from django.conf import settings
from django.db import models

from apps.user.enums import UserRoleEnum
from services.utils.utility import db_code_generator


def generate_user_profile_code():
    return db_code_generator(model_name="user.UserProfile", prefix="UPR")


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    code = models.CharField(max_length=30, unique=True, default=generate_user_profile_code)
    first_name = models.CharField(max_length=50, null=True, blank=True)
    last_name = models.CharField(max_length=50, null=True, blank=True)
    email = models.EmailField(max_length=255)
    role = models.CharField(
        max_length=50, blank=True, null=True, choices=UserRoleEnum.choices(), default=UserRoleEnum.CUSTOMER
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)

    is_email_verified = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.first_name} {self.last_name}".strip() or self.email

    @property
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.email
