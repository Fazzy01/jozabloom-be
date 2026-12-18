from services.utils.enums import CustomEnum


class EventStatusEnum(CustomEnum):
    CONFIRMED = "confirmed"
    PLANNED = "planned"
    PAST = "past"
    CONCEPT = "concept"

    @classmethod
    def choices(cls):
        return (
            (cls.CONFIRMED, "Confirmed — upcoming"),
            (cls.PLANNED, "Upcoming programme (date TBC)"),
            (cls.PAST, "Past event"),
            (cls.CONCEPT, "Concept in development"),
        )
