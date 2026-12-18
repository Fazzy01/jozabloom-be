from rest_framework import serializers


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True)


class RegistrationSerializer(serializers.Serializer):
    first_name = serializers.CharField(required=True)
    last_name = serializers.CharField(required=True)
    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True)


class ResendEmailConfirmationTokenSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)


class OTPSerializer(serializers.Serializer):
    otp = serializers.CharField(required=True, max_length=100)


class PasswordSerializer(serializers.Serializer):
    token = serializers.CharField(required=True)
    password = serializers.CharField(required=True, max_length=100)
