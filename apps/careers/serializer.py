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
    cover_note = serializers.CharField(required=False, allow_blank=True, max_length=5000)

    CV_EXTENSIONS = (".pdf", ".doc", ".docx")
    CV_MAX_BYTES = 5 * 1024 * 1024

    def validate_cv(self, value):
        import os

        if os.path.splitext(value.name)[1].lower() not in self.CV_EXTENSIONS:
            raise serializers.ValidationError("Please upload your CV as a PDF or Word document.")
        if value.size > self.CV_MAX_BYTES:
            raise serializers.ValidationError("CVs must be 5 MB or smaller.")
        return value

    def validate_vacancy(self, value):
        from django.utils import timezone

        if value.closing_date < timezone.localdate():
            raise serializers.ValidationError("Applications for this role have closed.")
        return value


class JobApplicationSerializer(serializers.ModelSerializer):
    vacancy = serializers.CharField(source="vacancy.title", read_only=True)

    class Meta:
        model = JobApplication
        fields = ["id", "vacancy", "full_name", "email", "phone", "created_at"]


class VacancyAdminSerializer(serializers.ModelSerializer):
    application_count = serializers.SerializerMethodField()

    class Meta:
        model = Vacancy
        fields = [
            "id", "title", "location", "hours", "description", "closing_date",
            "application_email", "is_active", "application_count", "created_at",
        ]

    def get_application_count(self, obj):
        return obj.applications.count()


class JobApplicationAdminSerializer(serializers.ModelSerializer):
    vacancy = serializers.CharField(source="vacancy.title", read_only=True)
    vacancy_id = serializers.IntegerField(read_only=True)
    has_cv = serializers.SerializerMethodField()
    cv_filename = serializers.SerializerMethodField()

    class Meta:
        model = JobApplication
        fields = [
            "id", "vacancy", "vacancy_id", "full_name", "email", "phone",
            "cover_note", "has_cv", "cv_filename", "created_at",
        ]

    def get_has_cv(self, obj):
        return bool(obj.cv)

    def get_cv_filename(self, obj):
        import os

        return os.path.basename(obj.cv.name) if obj.cv else None
