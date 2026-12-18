from services.utils.enums import CustomEnum


class OrderStatusEnum(CustomEnum):
    PENDING = "pending"
    PAID = "paid"
    FULFILLED = "fulfilled"
    CANCELLED = "cancelled"
    FAILED = "failed"

    @classmethod
    def choices(cls):
        return (
            (cls.PENDING, "Pending"),
            (cls.PAID, "Paid"),
            (cls.FULFILLED, "Fulfilled"),
            (cls.CANCELLED, "Cancelled"),
            (cls.FAILED, "Failed"),
        )
