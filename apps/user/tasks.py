import logging
import traceback

from celery import shared_task
from django.conf import settings

from services.utils.mailer import EmailHandler

logger = logging.getLogger("default")


@shared_task
def send_email_task(to, subject, template, context, reply_to=None, files=None, logo=None):
    """
    Sends a templated HTML email in the background.
    Required: to, subject, template, context.
    """
    content = {**context, "BASE_URL": settings.BASE_URL}
    try:
        email_handler = EmailHandler(to=to, subject=subject, reply_to=reply_to, files=files)
        email_handler.html(template=template, context=content, logos=logo)
        resp = email_handler.send()
        return {"code": 200, "message": "Ok", "resp": resp}
    except Exception as ex:
        logger.error(traceback.format_exc())
        return {"code": 400, "message": str(ex)}
