from rest_framework import status

from apps.events.action import delete_event, update_event
from apps.events.models import Event
from apps.events.selector import filter_past_events, filter_programme_concepts, filter_upcoming_events
from apps.events.serializer import EventAdminSerializer, EventCreateSerializer, EventSerializer
from services.utils.base import BaseNoAuthViewSet, SuperAdminGenericAPIView


class UpcomingEventListView(BaseNoAuthViewSet):
    serializer_class = EventSerializer

    def get(self, request, *args, **kwargs):
        events = filter_upcoming_events()
        return self.generic_response(self.serializer_class(events, many=True).data)


class PastEventListView(BaseNoAuthViewSet):
    serializer_class = EventSerializer

    def get(self, request, *args, **kwargs):
        events = filter_past_events()
        return self.generic_response(self.serializer_class(events, many=True).data)


class ProgrammeConceptListView(BaseNoAuthViewSet):
    serializer_class = EventSerializer

    def get(self, request, *args, **kwargs):
        events = filter_programme_concepts()
        return self.generic_response(self.serializer_class(events, many=True).data)


class AdminEventListCreateView(SuperAdminGenericAPIView):
    serializer_class = EventCreateSerializer
    list_read_serializer = EventAdminSerializer
    filterset_fields = ["status", "is_active"]

    def get_queryset(self):
        return Event.objects.all().order_by("-created_at")

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.serializer_class)
        event = Event.objects.create(**data)
        return self.generic_response(
            {"message": "Event created successfully", "event": EventAdminSerializer(event).data},
            status_code=status.HTTP_201_CREATED,
        )


class AdminEventDetailView(SuperAdminGenericAPIView):
    serializer_class = EventCreateSerializer
    detail_read_serializer = EventAdminSerializer

    def get_queryset(self):
        return Event.objects.all()

    def patch(self, request, *args, **kwargs):
        event = self.get_object()
        data = self.validate_partial_serializer_data(self.serializer_class)
        event = update_event(event, data)
        return self.generic_response(
            {"message": "Event updated successfully", "event": EventAdminSerializer(event).data}
        )

    def delete_instance(self, instance):
        delete_event(instance)
