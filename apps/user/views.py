from apps.user.action import update_user_profile
from apps.user.selector import select_profile_by_user
from apps.user.serializer import UserProfilePatchSerializer, UserSerializer
from services.utils.base import AuthenticatedGenericAPIView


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
