from email_validator import validate_email, EmailNotValidError
from password_validator import PasswordValidator


def check_email(email: str):
    context = {"status": True}
    try:
        email_info = validate_email(email, check_deliverability=False)
        context.update({"email": email_info.normalized})
    except EmailNotValidError as ex:
        context.update({"status": False, "message": str(ex)})
    except Exception as ex:
        context.update({"status": False, "message": str(ex)})
    return context


def password_validator(password: str) -> dict:
    context = {"status": True}
    schema = PasswordValidator()
    schema.min(8).max(
        100
    ).has().uppercase().has().lowercase().has().digits().has().no().spaces()
    if schema.validate(password) is False:
        context.update(
            {
                "status": False,
                "message": "Oops! It looks like your password does not meet requirements. "
                "Kindly ensure your password is at least 8 characters and includes "
                "an uppercase letter, a lowercase letter, and a digit.",
            }
        )
        return context
    return context
