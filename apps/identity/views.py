from datetime import datetime

import pytz
from django.conf import settings
from django.contrib.auth import authenticate
from django.utils.timezone import make_aware
from rest_framework import status

from apps.identity.action import (
    create_auth_token,
    create_update_superuser_profile,
    delete_auth_token,
    get_tokens_for_user,
)
from apps.identity.enums import AuthTokenEnum, AuthTokenStatusEnum
from apps.identity.function import (
    registration_validation,
    send_email_otp_verification,
    send_password_reset_otp,
    verify_otp,
)
from apps.identity.selector import filter_auth_token
from apps.identity.serializer import (
    LoginSerializer,
    OTPSerializer,
    PasswordSerializer,
    RegistrationSerializer,
    ResendEmailConfirmationTokenSerializer,
)
from apps.user.action import (
    create_user,
    create_user_profile,
    update_user,
    update_user_password,
    update_user_profile,
)
from apps.user.selector import select_profile_by_email, select_profile_by_user
from apps.user.serializer import UserSerializer
from services.custom_errors import ObjectNotFoundException, ValidationError
from services.utils.base import BaseNoAuthViewSet
from services.utils.validation import check_email, password_validator


class LoginView(BaseNoAuthViewSet):
    login_serializer = LoginSerializer
    serializer_class = UserSerializer

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.login_serializer)

        email_status = check_email(email=data.get("email"))
        if email_status.get("status") is False:
            raise ValidationError(email_status.get("message"))

        user = authenticate(request, username=data.get("email"), password=data.get("password"))
        if user is None:
            raise ValidationError(
                "We're sorry, but we couldn't verify your email and password combination"
            )

        if user.is_superuser:
            create_update_superuser_profile(user)

        user_profile = select_profile_by_user(user)
        if not user_profile:
            raise ValidationError(
                "Sorry, your request could not be completed. Kindly try again or contact support"
            )

        user.last_login = make_aware(datetime.now(), timezone=pytz.timezone(settings.TIME_ZONE))
        user.save(update_fields=["last_login"])

        context = {
            "token": get_tokens_for_user(user),
            "user": self.serializer_class(user_profile).data,
        }
        return self.generic_response(context, status_code=status.HTTP_200_OK)


class UserRegistrationView(BaseNoAuthViewSet):
    registration_serializer = RegistrationSerializer

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.registration_serializer)

        validator = registration_validation(data=data, validate_password=True)
        if validator.get("status") is False:
            raise ValidationError(validator.get("message"))

        user = create_user(data={"email": data.get("email"), "password": data.get("password")})
        data.pop("password")
        data.update({"user": user})
        profile = create_user_profile(data=data)

        auth_token = create_auth_token(user=profile, auth_type=AuthTokenEnum.EMAIL_VERIFICATION)
        send_email_otp_verification(user=profile, otp=auth_token.token)

        return self.generic_response(
            {"message": "Account created successfully. Check your email for a verification code."},
            status_code=status.HTTP_201_CREATED,
        )


class EmailVerificationView(BaseNoAuthViewSet):
    serializer_class = OTPSerializer

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.serializer_class)

        instance = verify_otp(
            otp=data.get("otp"),
            auth_type=AuthTokenEnum.EMAIL_VERIFICATION,
            status=AuthTokenStatusEnum.PENDING,
        )
        user_profile = instance.user

        update_user(user=user_profile.user, data={"is_active": True})
        update_user_profile(profile=user_profile, data={"is_email_verified": True})
        delete_auth_token(instance)

        return self.generic_response({"message": "Email verified successfully"})


class ResendEmailVerificationView(BaseNoAuthViewSet):
    serializer_class = ResendEmailConfirmationTokenSerializer

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.serializer_class)

        user_profile = select_profile_by_email(email=data.get("email"))
        if not user_profile:
            raise ObjectNotFoundException("User with this email does not exist")
        if user_profile.is_email_verified:
            raise ValidationError("This email is already verified")

        delete_auth_token(
            filter_auth_token(user=user_profile, type=AuthTokenEnum.EMAIL_VERIFICATION)
        )

        auth_token = create_auth_token(user=user_profile, auth_type=AuthTokenEnum.EMAIL_VERIFICATION)
        send_email_otp_verification(user=user_profile, otp=auth_token.token)

        return self.generic_response({"message": "OTP sent successfully"})


class ForgetPasswordView(BaseNoAuthViewSet):
    check_email_serializer = ResendEmailConfirmationTokenSerializer

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.check_email_serializer)

        user_profile = select_profile_by_email(email=data.get("email"))
        if not user_profile:
            raise ObjectNotFoundException("User with this email does not exist")

        delete_auth_token(filter_auth_token(user=user_profile, type=AuthTokenEnum.RESET_TOKEN))

        auth_token = create_auth_token(user=user_profile, auth_type=AuthTokenEnum.RESET_TOKEN)
        send_password_reset_otp(user=user_profile, otp=auth_token.token)

        return self.generic_response({"message": "Password reset OTP sent successfully"})


class ConfirmOtpView(BaseNoAuthViewSet):
    check_otp_serializer = OTPSerializer

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.check_otp_serializer)

        instance = verify_otp(
            otp=data.get("otp"), auth_type=AuthTokenEnum.RESET_TOKEN, status=AuthTokenStatusEnum.PENDING
        )

        auth_token = create_auth_token(user=instance.user, auth_type=AuthTokenEnum.RESET_CONFIRM_TOKEN)
        delete_auth_token(instance)

        return self.generic_response({"message": "OTP confirmed successfully", "token": auth_token.token})


class CreateNewPasswordView(BaseNoAuthViewSet):
    check_otp_serializer = PasswordSerializer

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.check_otp_serializer)

        instance = verify_otp(
            otp=data.get("token"),
            auth_type=AuthTokenEnum.RESET_CONFIRM_TOKEN,
            status=AuthTokenStatusEnum.PENDING,
        )

        password_status = password_validator(data.get("password"))
        if password_status.get("status") is False:
            raise ValidationError(password_status.get("message"))

        update_user_password(user=instance.user.user, password=data.get("password"))
        delete_auth_token(instance)

        return self.generic_response({"message": "New password created successfully"})
