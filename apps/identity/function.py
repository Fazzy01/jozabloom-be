import logging
from datetime import date

from django.conf import settings

from apps.identity.enums import AuthTokenStatusEnum
from apps.identity.selector import filter_auth_token
from apps.user.selector import select_user_by_email
from services.custom_errors import ObjectNotFoundException, ValidationError
from services.utils.enums import EmailTemplateEnum
from services.utils.utility import get_today_date
from services.utils.validation import check_email, password_validator

logger = logging.getLogger("default")


def registration_validation(data: dict, validate_password=True) -> dict:
    context = {"status": True}
    if not data.get("email"):
        return {"status": False, "message": "Email is required"}

    email_response = check_email(data.get("email"))
    if email_response.get("status") is False:
        return email_response
    data.update({"email": email_response.get("email")})

    if select_user_by_email(email=data.get("email")):
        return {"status": False, "message": "Email already in use, kindly try another"}

    if validate_password:
        password = password_validator(data.get("password"))
        if password.get("status") is False:
            return password

    context.update({"data": data})
    return context


def send_email_otp_verification(user, otp):
    from apps.user.tasks import send_email_task

    try:
        send_email_task.delay(
            to=f"{user.email}",
            subject="Email Verification OTP",
            template=EmailTemplateEnum.EMAIL_VERIFICATION,
            context={
                "name": user.get_full_name,
                "token": otp,
                "year": date.today().year,
                "title": "Verify your email",
            },
            reply_to=f"{settings.EMAIL_HOST_USER}",
        )
    except Exception as ex:
        logger.error(f"Something went wrong while sending email due to {str(ex)}")


def send_password_reset_otp(user, otp):
    from apps.user.tasks import send_email_task

    try:
        send_email_task.delay(
            to=f"{user.email}",
            subject="Password Reset OTP",
            template=EmailTemplateEnum.PASSWORD_RESET_OTP,
            context={
                "name": user.get_full_name,
                "token": otp,
                "year": date.today().year,
                "title": "Reset your password",
            },
            reply_to=f"{settings.EMAIL_HOST_USER}",
        )
    except Exception as ex:
        logger.error(f"Something went wrong while sending email due to {str(ex)}")


def verify_otp(otp: str, auth_type: str, status: str = AuthTokenStatusEnum.PENDING):
    today = get_today_date()
    instance = filter_auth_token(token=otp, status=status, type=auth_type).first()
    if not instance:
        raise ObjectNotFoundException("We could not validate the supplied OTP, kindly try again")

    if instance.expiry and today > instance.expiry:
        raise ValidationError(
            "This code has expired, kindly request a new one"
        )
    if not instance.user:
        raise ObjectNotFoundException("We could not validate the supplied OTP, kindly try again")
    return instance
