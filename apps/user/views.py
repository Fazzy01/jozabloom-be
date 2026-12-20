import uuid

from django.core.files.storage import default_storage
from django.utils import timezone
from PIL import Image
from rest_framework import status

from apps.user.action import update_user_profile
from apps.user.selector import select_profile_by_user
from apps.user.serializer import UserProfilePatchSerializer, UserSerializer
from services.custom_errors import ValidationError
from services.utils.base import AuthenticatedGenericAPIView, SuperAdminGenericAPIView


class UserProfileView(AuthenticatedGenericAPIView):
    serializer_class = UserSerializer
    patch_serializer = UserProfilePatchSerializer

    def get(self, request, *args, **kwargs):
        profile = select_profile_by_user(request.user)
        return self.generic_response(self.serializer_class(profile).data, status_code=200)

    def patch(self, request, *args, **kwargs):
        incoming_data = self.validate_serializer_data(serializer=self.patch_serializer)
        profile = select_profile_by_user(request.user)
        new_profile = update_user_profile(profile, incoming_data)
        return self.generic_response(self.serializer_class(new_profile).data, status_code=200)


class AdminImageUploadView(SuperAdminGenericAPIView):
    """
    Admin uploads an image file (product photo, professional headshot, article cover...).
    Returns its public URL, which goes into the record's `image` field like a pasted URL would.
    """

    MAX_BYTES = 5 * 1024 * 1024
    FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp", "GIF": "gif"}

    def post(self, request, *args, **kwargs):
        upload = request.FILES.get("image")
        if not upload:
            raise ValidationError("Choose an image to upload.")
        if upload.size > self.MAX_BYTES:
            raise ValidationError("Images must be 5 MB or smaller.")

        # Identify the real format from the file's contents, never from its name.
        try:
            with Image.open(upload) as img:
                img.verify()
                fmt = img.format
        except Exception:
            raise ValidationError("That file isn't a valid image.")
        if fmt not in self.FORMATS:
            raise ValidationError("Upload a JPG, PNG, WebP or GIF image.")

        upload.seek(0)
        path = default_storage.save(
            f"uploads/{timezone.now():%Y/%m}/{uuid.uuid4().hex}.{self.FORMATS[fmt]}", upload
        )
        return self.generic_response(
            {"url": request.build_absolute_uri(default_storage.url(path))}, status_code=status.HTTP_201_CREATED
        )
