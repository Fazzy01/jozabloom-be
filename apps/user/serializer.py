from rest_framework import serializers

from apps.user.models import UserProfile


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = ["code", "first_name", "last_name", "email", "role", "is_email_verified"]


class UserProfilePatchSerializer(serializers.Serializer):
    first_name = serializers.CharField(required=False)
    last_name = serializers.CharField(required=False)
