from rest_framework import serializers

from apps.contact.models import ContactMessage


class ContactMessageCreateSerializer(serializers.Serializer):
    full_name = serializers.CharField(required=True, max_length=150)
    email = serializers.EmailField(required=True)
    subject = serializers.CharField(required=False, allow_blank=True, max_length=200)
    message = serializers.CharField(required=True)


class ContactMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = ["id", "full_name", "email", "subject", "message", "is_read", "created_at"]


class ContactMessagePatchSerializer(serializers.Serializer):
    is_read = serializers.BooleanField(required=False)
