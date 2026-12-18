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


def queue_email(**kwargs):
    """
    Queues send_email_task on Celery. If the broker (Redis) can't be reached, sends the email
    right away in this process instead, so OTPs and confirmations are never silently dropped.
    Takes the same keyword arguments as send_email_task.
    """
    try:
        return send_email_task.delay(**kwargs)
    except Exception as ex:
        logger.warning(f"Email queue unavailable ({ex}) — sending '{kwargs.get('subject')}' directly")
        result = send_email_task(**kwargs)
        if result.get("code") != 200:
            raise RuntimeError(result.get("message"))
        return result
