from services.utils.enums import CustomEnum


class UserRoleEnum(CustomEnum):
    CUSTOMER = "Customer"
    STAFF = "Staff"
    SUPER_ADMIN = "Super_Admin"

    @classmethod
    def choices(cls):
        return (
            (cls.CUSTOMER, "Customer"),
            (cls.STAFF, "Staff"),
            (cls.SUPER_ADMIN, "Super Admin"),
        )
