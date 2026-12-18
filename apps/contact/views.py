from rest_framework import status

from apps.contact.action import delete_contact_message, update_contact_message
from apps.contact.models import ContactMessage
from apps.contact.serializer import (
    ContactMessageCreateSerializer,
    ContactMessagePatchSerializer,
    ContactMessageSerializer,
)
from services.utils.base import BaseNoAuthViewSet, SuperAdminGenericAPIView


class ContactMessageCreateView(BaseNoAuthViewSet):
    serializer_class = ContactMessageCreateSerializer

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.serializer_class)
        message = ContactMessage.objects.create(**data)
        return self.generic_response(
            {
                "message": "Thank you — your message has been sent.",
                "contact": ContactMessageSerializer(message).data,
            },
            status_code=status.HTTP_201_CREATED,
        )


class AdminContactMessageListView(SuperAdminGenericAPIView):
    list_read_serializer = ContactMessageSerializer
    filterset_fields = ["is_read"]

    def get_queryset(self):
        return ContactMessage.objects.all().order_by("-created_at")

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)


class AdminContactMessageDetailView(SuperAdminGenericAPIView):
    serializer_class = ContactMessagePatchSerializer
    detail_read_serializer = ContactMessageSerializer

    def get_queryset(self):
        return ContactMessage.objects.all()

    def patch(self, request, *args, **kwargs):
        message = self.get_object()
        data = self.validate_partial_serializer_data(self.serializer_class)
        message = update_contact_message(message, data)
        return self.generic_response(
            {"message": "Message updated successfully", "contact": ContactMessageSerializer(message).data}
        )

    def delete_instance(self, instance):
        delete_contact_message(instance)
