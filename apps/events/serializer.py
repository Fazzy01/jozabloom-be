from rest_framework import serializers

from apps.events.enums import EventStatusEnum
from apps.events.models import Event


class EventSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = ["code", "title", "description", "status", "date", "location", "image"]


class EventCreateSerializer(serializers.Serializer):
    title = serializers.CharField(required=True, max_length=200)
    description = serializers.CharField(required=False, allow_blank=True)
    status = serializers.ChoiceField(
        choices=EventStatusEnum.choices(), required=False, default=EventStatusEnum.CONCEPT
    )
    date = serializers.CharField(required=False, allow_blank=True, max_length=100)
    location = serializers.CharField(required=False, allow_blank=True, max_length=200)
    image = serializers.URLField(required=False, allow_null=True, allow_blank=True, max_length=500)
    is_active = serializers.BooleanField(required=False, default=True)


class EventAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = [
            "id",
            "code",
            "title",
            "description",
            "status",
            "date",
            "location",
            "image",
            "is_active",
            "created_at",
            "updated_at",
        ]
