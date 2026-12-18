from services.utils.enums import CustomEnum


class AuthTokenEnum(CustomEnum):
    RESET_TOKEN = "reset_token"
    RESET_CONFIRM_TOKEN = "reset_confirm_token"
    EMAIL_VERIFICATION = "email_verification"
    NONE_ENUM = "none"

    @classmethod
    def choices(cls):
        return (
            (cls.RESET_TOKEN, "Reset Token"),
            (cls.RESET_CONFIRM_TOKEN, "Reset Confirmation Token"),
            (cls.EMAIL_VERIFICATION, "Email Verification"),
            (cls.NONE_ENUM, "None"),
        )


class AuthTokenStatusEnum(CustomEnum):
    PENDING = "pending"
    USED = "used"


class IdentityModelEnum(CustomEnum):
    AUTH_TOKEN = "identity.AuthToken"
