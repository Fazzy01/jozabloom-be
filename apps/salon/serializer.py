from rest_framework import serializers

from apps.salon.models import Booking, HairSubcategory, PriceListItem, Professional, ServiceCategory


class ServiceCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceCategory
        fields = ["id", "key", "title", "description", "icon"]


class ServiceCategoryCreateSerializer(serializers.Serializer):
    key = serializers.SlugField(required=True, max_length=60)
    title = serializers.CharField(required=True, max_length=120)
    description = serializers.CharField(required=False, allow_blank=True, max_length=255)
    icon = serializers.CharField(
        required=False, allow_blank=True, max_length=60, help_text="lucide-react icon name, e.g. 'scissors'"
    )
    order = serializers.IntegerField(required=False, default=0)
    is_active = serializers.BooleanField(required=False, default=True)

    def validate_key(self, value):
        if ServiceCategory.objects.filter(key=value).exists():
            raise serializers.ValidationError("A service category with this key already exists.")
        return value


class ServiceCategoryAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceCategory
        fields = [
            "id",
            "key",
            "title",
            "description",
            "icon",
            "order",
            "is_active",
            "created_at",
            "updated_at",
        ]


class HairSubcategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = HairSubcategory
        fields = ["id", "name"]


class ProfessionalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Professional
        fields = ["id", "name", "role", "image", "bio"]


class PriceListItemSerializer(serializers.ModelSerializer):
    category = serializers.CharField(source="category.title", read_only=True)

    class Meta:
        model = PriceListItem
        fields = ["id", "category", "service", "price"]


class PriceListItemCreateSerializer(serializers.Serializer):
    category = serializers.SlugRelatedField(
        slug_field="key", queryset=ServiceCategory.objects.filter(is_active=True)
    )
    service = serializers.CharField(required=True, max_length=150)
    price = serializers.DecimalField(required=True, max_digits=8, decimal_places=2)
    order = serializers.IntegerField(required=False, default=0)
    is_active = serializers.BooleanField(required=False, default=True)


class PriceListItemAdminSerializer(serializers.ModelSerializer):
    category = serializers.CharField(source="category.title", read_only=True)
    category_key = serializers.CharField(source="category.key", read_only=True)

    class Meta:
        model = PriceListItem
        fields = [
            "id",
            "category",
            "category_key",
            "service",
            "price",
            "order",
            "is_active",
            "created_at",
            "updated_at",
        ]


class BookingCreateSerializer(serializers.Serializer):
    customer_name = serializers.CharField(required=True, max_length=150)
    customer_email = serializers.EmailField(required=True)
    customer_phone = serializers.CharField(required=False, allow_blank=True, max_length=30)
    category = serializers.SlugRelatedField(
        slug_field="key", queryset=ServiceCategory.objects.filter(is_active=True)
    )
    professional = serializers.PrimaryKeyRelatedField(
        queryset=Professional.objects.filter(is_active=True), required=False, allow_null=True
    )
    date = serializers.DateField(required=True)
    time = serializers.TimeField(required=True)
    notes = serializers.CharField(required=False, allow_blank=True)


class BookingSerializer(serializers.ModelSerializer):
    category = serializers.CharField(source="category.title", read_only=True)
    professional = serializers.CharField(source="professional.name", read_only=True, allow_null=True)

    class Meta:
        model = Booking
        fields = [
            "code",
            "customer_name",
            "customer_email",
            "customer_phone",
            "category",
            "professional",
            "date",
            "time",
            "status",
            "created_at",
        ]


class BookingAdminSerializer(serializers.ModelSerializer):
    category = serializers.CharField(source="category.title", read_only=True)
    professional = serializers.CharField(source="professional.name", read_only=True, allow_null=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "code",
            "customer_name",
            "customer_email",
            "customer_phone",
            "category",
            "professional",
            "date",
            "time",
            "notes",
            "status",
            "created_at",
            "updated_at",
        ]


class ProfessionalAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Professional
        fields = ["id", "name", "role", "image", "bio", "order", "is_active"]


class BookingStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["pending", "confirmed", "cancelled", "completed"])


class HairSubcategoryAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = HairSubcategory
        fields = ["id", "name", "order", "is_active"]
