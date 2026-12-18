from services.utils.enums import CustomEnum


class BookingStatusEnum(CustomEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"

    @classmethod
    def choices(cls):
        return (
            (cls.PENDING, "Pending"),
            (cls.CONFIRMED, "Confirmed"),
            (cls.CANCELLED, "Cancelled"),
            (cls.COMPLETED, "Completed"),
        )
