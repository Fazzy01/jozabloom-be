from rest_framework import serializers

from apps.careers.models import JobApplication, Vacancy


class VacancySerializer(serializers.ModelSerializer):
    class Meta:
        model = Vacancy
        fields = ["id", "title", "location", "hours", "description", "closing_date"]


class JobApplicationCreateSerializer(serializers.Serializer):
    vacancy = serializers.PrimaryKeyRelatedField(
        queryset=Vacancy.objects.filter(is_active=True)
    )
    full_name = serializers.CharField(required=True, max_length=150)
    email = serializers.EmailField(required=True)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=30)
    cv = serializers.FileField(required=True)
    cover_note = serializers.CharField(required=False, allow_blank=True)


class JobApplicationSerializer(serializers.ModelSerializer):
    vacancy = serializers.CharField(source="vacancy.title", read_only=True)

    class Meta:
        model = JobApplication
        fields = ["id", "vacancy", "full_name", "email", "phone", "created_at"]
