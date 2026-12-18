from django.db import models

from apps.identity.enums import AuthTokenEnum, AuthTokenStatusEnum


class AuthToken(models.Model):
    """Short-lived OTP token used for email verification and password reset."""

    user = models.ForeignKey(
        "user.UserProfile", on_delete=models.CASCADE, null=True, blank=True
    )
    type = models.CharField(
        max_length=200, choices=AuthTokenEnum.choices(), default=AuthTokenEnum.NONE_ENUM
    )
    token = models.CharField(max_length=255, null=True, blank=True)
    status = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        choices=AuthTokenStatusEnum.choices(),
        default=AuthTokenStatusEnum.PENDING,
    )
    expiry = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, editable=False, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, editable=False)

    def __str__(self):
        return f"{self.type} — {self.user}"
