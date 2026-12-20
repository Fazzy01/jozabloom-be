from rest_framework import serializers

from apps.academy.models import Course, Educator, Enrolment


class EducatorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Educator
        fields = ["id", "name", "speciality", "image", "bio"]


class CourseSerializer(serializers.ModelSerializer):
    educator = serializers.CharField(source="educator.name", read_only=True, allow_null=True)

    class Meta:
        model = Course
        fields = [
            "code",
            "title",
            "type",
            "level",
            "description",
            "educator",
            "date",
            "location",
            "duration",
            "price",
            "requirements",
            "image",
        ]


class CourseCreateSerializer(serializers.Serializer):
    title = serializers.CharField(required=True, max_length=200)
    type = serializers.CharField(required=True, max_length=60)
    level = serializers.CharField(required=False, allow_blank=True, max_length=60)
    description = serializers.CharField(required=False, allow_blank=True)
    educator = serializers.PrimaryKeyRelatedField(
        queryset=Educator.objects.filter(is_active=True), required=False, allow_null=True
    )
    date = serializers.DateField(required=False, allow_null=True)
    location = serializers.CharField(required=False, allow_blank=True, max_length=200)
    duration = serializers.CharField(required=False, allow_blank=True, max_length=100)
    price = serializers.DecimalField(required=True, max_digits=8, decimal_places=2)
    requirements = serializers.CharField(required=False, allow_blank=True)
    image = serializers.URLField(required=False, allow_null=True, allow_blank=True, max_length=500)
    is_active = serializers.BooleanField(required=False, default=True)


class CourseAdminSerializer(serializers.ModelSerializer):
    educator = serializers.CharField(source="educator.name", read_only=True, allow_null=True)
    educator_id = serializers.IntegerField(source="educator.id", read_only=True, allow_null=True)

    class Meta:
        model = Course
        fields = [
            "id",
            "code",
            "title",
            "type",
            "level",
            "description",
            "educator",
            "educator_id",
            "date",
            "location",
            "duration",
            "price",
            "requirements",
            "image",
            "is_active",
            "created_at",
            "updated_at",
        ]


class EnrolmentCreateSerializer(serializers.Serializer):
    course = serializers.SlugRelatedField(
        slug_field="code", queryset=Course.objects.filter(is_active=True)
    )
    full_name = serializers.CharField(required=True, max_length=150)
    email = serializers.EmailField(required=True)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=30)


class EnrolmentSerializer(serializers.ModelSerializer):
    course = serializers.CharField(source="course.title", read_only=True)

    class Meta:
        model = Enrolment
        fields = ["code", "course", "full_name", "email", "phone", "created_at"]


class EducatorAdminSerializer(serializers.ModelSerializer):
    course_count = serializers.SerializerMethodField()

    class Meta:
        model = Educator
        fields = ["id", "name", "speciality", "image", "bio", "order", "is_active", "course_count"]

    def get_course_count(self, obj):
        return obj.courses.count()
