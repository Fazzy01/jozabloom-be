from apps.events.enums import EventStatusEnum
from apps.events.models import Event


def filter_events(**kwargs):
    return Event.objects.filter(is_active=True, **kwargs)


def filter_upcoming_events():
    return filter_events(status__in=[EventStatusEnum.CONFIRMED, EventStatusEnum.PLANNED])


def filter_past_events():
    return filter_events(status=EventStatusEnum.PAST)


def filter_programme_concepts():
    return filter_events(status=EventStatusEnum.CONCEPT)
