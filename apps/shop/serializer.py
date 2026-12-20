from rest_framework import serializers

from apps.shop.models import Category, Order, OrderItem, Product


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug"]


class ProductListSerializer(serializers.ModelSerializer):
    category = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Product
        fields = ["slug", "name", "category", "price", "badge", "image", "in_stock"]


class ProductDetailSerializer(serializers.ModelSerializer):
    category = serializers.CharField(source="category.name", read_only=True)
    category_slug = serializers.CharField(source="category.slug", read_only=True)

    class Meta:
        model = Product
        fields = [
            "slug",
            "name",
            "category",
            "category_slug",
            "price",
            "badge",
            "image",
            "description",
            "features",
            "in_stock",
        ]


class OrderItemInputSerializer(serializers.Serializer):
    slug = serializers.SlugField(required=True)
    quantity = serializers.IntegerField(required=True, min_value=1)


class VerifyPaymentSerializer(serializers.Serializer):
    order_code = serializers.CharField(required=True, max_length=30)
    paypal_order_id = serializers.CharField(required=True, max_length=64)


class OrderCreateSerializer(serializers.Serializer):
    customer_name = serializers.CharField(required=True, max_length=150)
    customer_email = serializers.EmailField(required=True)
    customer_phone = serializers.CharField(required=False, allow_blank=True, max_length=30)
    shipping_address = serializers.CharField(required=False, allow_blank=True)
    items = OrderItemInputSerializer(many=True, required=True)


class OrderItemSerializer(serializers.ModelSerializer):
    product = serializers.CharField(source="product.name", read_only=True)
    line_total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ["product", "quantity", "unit_price", "line_total"]


class ProductCreateSerializer(serializers.Serializer):
    name = serializers.CharField(required=True, max_length=200)
    category = serializers.SlugRelatedField(
        slug_field="slug", queryset=Category.objects.filter(is_active=True)
    )
    price = serializers.DecimalField(required=True, max_digits=8, decimal_places=2)
    badge = serializers.CharField(required=False, allow_blank=True, max_length=60)
    image = serializers.URLField(required=False, allow_null=True, allow_blank=True, max_length=500)
    description = serializers.CharField(required=False, allow_blank=True)
    features = serializers.ListField(child=serializers.CharField(), required=False)
    in_stock = serializers.BooleanField(required=False, default=True)
    is_active = serializers.BooleanField(required=False, default=True)


class ProductAdminSerializer(serializers.ModelSerializer):
    category = serializers.CharField(source="category.name", read_only=True)
    category_slug = serializers.CharField(source="category.slug", read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "slug",
            "name",
            "category",
            "category_slug",
            "price",
            "badge",
            "image",
            "description",
            "features",
            "in_stock",
            "is_active",
            "created_at",
            "updated_at",
        ]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "code",
            "customer_name",
            "customer_email",
            "subtotal",
            "total",
            "status",
            "payment_method",
            "paypal_capture_id",
            "items",
            "created_at",
        ]


class OrderAdminSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "code",
            "customer_name",
            "customer_email",
            "customer_phone",
            "shipping_address",
            "subtotal",
            "total",
            "status",
            "payment_method",
            "paypal_order_id",
            "paypal_capture_id",
            "items",
            "created_at",
        ]


class CategoryAdminSerializer(serializers.ModelSerializer):
    product_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "order", "is_active", "product_count"]
        extra_kwargs = {"slug": {"required": False}}

    def get_product_count(self, obj):
        return obj.products.count()

    def validate(self, attrs):
        from services.utils.admin_crud import unique_slug

        if not self.instance and not attrs.get("slug"):
            attrs["slug"] = unique_slug(Category, attrs.get("name", ""), max_length=140, fallback="category")
        return attrs


class OrderStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["fulfilled", "cancelled"])
