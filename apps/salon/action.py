import logging
from datetime import date

from django.conf import settings

from apps.salon.models import Booking
from services.utils.enums import EmailTemplateEnum

logger = logging.getLogger("default")


def create_booking(data):
    booking = Booking.objects.create(**data)
    _send_booking_confirmation(booking)
    return booking


def _send_booking_confirmation(booking):
    from apps.user.tasks import send_email_task

    try:
        send_email_task.delay(
            to=booking.customer_email,
            subject="Your JOZA Bloom appointment request",
            template=EmailTemplateEnum.BOOKING_CONFIRMATION,
            context={
                "name": booking.customer_name,
                "booking_code": booking.code,
                "category": booking.category.title,
                "date": booking.date.strftime("%d %b %Y"),
                "time": booking.time.strftime("%H:%M"),
                "year": date.today().year,
                "title": "Appointment received",
            },
            reply_to=settings.EMAIL_HOST_USER,
        )
    except Exception as ex:
        logger.error(f"Could not send booking confirmation email: {ex}")


def update_booking_status(booking, status):
    booking.status = status
    booking.save(update_fields=["status", "updated_at"])
    return booking


def update_service_category(category, data):
    for key, value in data.items():
        setattr(category, key, value)
    category.save()
    return category


def delete_service_category(category):
    category.delete()


def update_price_list_item(item, data):
    for key, value in data.items():
        setattr(item, key, value)
    item.save()
    return item


def delete_price_list_item(item):
    item.delete()
