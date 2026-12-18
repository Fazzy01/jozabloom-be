from django.db import models

from apps.events.enums import EventStatusEnum
from services.utils.abstracts import BaseModel
from services.utils.utility import db_code_generator


def generate_event_code():
    return db_code_generator(model_name="events.Event", prefix="EVT")


class Event(BaseModel):
    """
    JOZA Bloom Creative & Events. One model covers confirmed upcoming events, planned
    (date TBC), past events and forward-looking programme concepts — status decides
    which section of the Creative & Events page it renders in.
    """

    code = models.CharField(max_length=30, unique=True, default=generate_event_code)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=EventStatusEnum.choices(), default=EventStatusEnum.CONCEPT
    )
    date = models.CharField(
        max_length=100, blank=True, help_text="Free text, e.g. '22 Mar 2027' or 'Summer 2027 (date TBC)'"
    )
    location = models.CharField(max_length=200, blank=True)
    image = models.URLField(max_length=500, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
