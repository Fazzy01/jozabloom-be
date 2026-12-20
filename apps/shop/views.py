from services.utils.admin_crud import admin_crud_views
import logging

import django_filters
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response

from apps.shop.action import (
    confirm_order_payment,
    create_order,
    create_product,
    delete_product,
    handle_paypal_capture_event,
    handle_paypal_order_approved,
    start_order_payment,
    update_product,
)
from apps.shop.enums import OrderStatusEnum
from apps.shop.models import Category, Order, Product
from apps.shop.selector import (
    filter_categories,
    filter_orders_by_user,
    filter_products,
    select_order_by_code,
    select_product_by_slug,
)
from apps.shop.serializer import (
    CategoryAdminSerializer,
    CategorySerializer,
    OrderAdminSerializer,
    OrderCreateSerializer,
    OrderSerializer,
    OrderStatusUpdateSerializer,
    ProductAdminSerializer,
    ProductCreateSerializer,
    ProductDetailSerializer,
    ProductListSerializer,
    VerifyPaymentSerializer,
)
from apps.user.selector import select_profile_by_user
from services.custom_errors import ObjectNotFoundException, ValidationError, WebhookException
from services.paypal import verify_webhook_signature
from services.utils.base import (
    AuthenticatedGenericAPIView,
    BaseGenericAPIView,
    BaseNoAuthViewSet,
    SuperAdminGenericAPIView,
)

logger = logging.getLogger("default")


class CategoryListView(BaseNoAuthViewSet):
    serializer_class = CategorySerializer

    def get(self, request, *args, **kwargs):
        categories = filter_categories()
        return self.generic_response(self.serializer_class(categories, many=True).data)


class ProductListView(BaseGenericAPIView):
    list_read_serializer = ProductListSerializer

    def get_queryset(self):
        queryset = filter_products()
        category = self.request.query_params.get("category")
        if category:
            queryset = queryset.filter(category__slug=category)
        return queryset

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)


class ProductDetailView(BaseNoAuthViewSet):
    serializer_class = ProductDetailSerializer

    def get(self, request, slug, *args, **kwargs):
        product = select_product_by_slug(slug)
        if not product:
            raise ObjectNotFoundException("Product not found")
        return self.generic_response(self.serializer_class(product).data)


class ProductAdminFilter(django_filters.FilterSet):
    category = django_filters.CharFilter(field_name="category__slug")

    class Meta:
        model = Product
        fields = ["category", "in_stock", "is_active"]


class AdminProductListCreateView(SuperAdminGenericAPIView):
    serializer_class = ProductCreateSerializer
    list_read_serializer = ProductAdminSerializer
    filterset_class = ProductAdminFilter

    def get_queryset(self):
        return Product.objects.all().select_related("category").order_by("-created_at")

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.serializer_class)
        product = create_product(data)
        return self.generic_response(
            {"message": "Product created successfully", "product": ProductAdminSerializer(product).data},
            status_code=status.HTTP_201_CREATED,
        )


class AdminProductDetailView(SuperAdminGenericAPIView):
    serializer_class = ProductCreateSerializer
    detail_read_serializer = ProductAdminSerializer

    def get_queryset(self):
        return Product.objects.all().select_related("category")

    def patch(self, request, *args, **kwargs):
        product = self.get_object()
        data = self.validate_partial_serializer_data(self.serializer_class)
        product = update_product(product, data)
        return self.generic_response(
            {"message": "Product updated successfully", "product": ProductAdminSerializer(product).data}
        )

    def destroy(self, request, *args, **kwargs):
        product = self.get_object()
        if product.order_items.exists():
            # Past orders must keep pointing at the product, so it can't be removed outright.
            # Take it off the shop instead.
            product.is_active = False
            product.save(update_fields=["is_active", "updated_at"])
            return self.generic_response(
                {
                    "deactivated": True,
                    "message": "This product has past orders, so it has been hidden from the shop "
                    "instead of deleted. Its order history is kept.",
                }
            )
        delete_product(product)
        return Response(status=status.HTTP_204_NO_CONTENT)


class OrderCreateView(BaseNoAuthViewSet):
    serializer_class = OrderCreateSerializer

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.serializer_class)

        cart_items = []
        for item in data["items"]:
            product = select_product_by_slug(item["slug"])
            if not product:
                raise ValidationError(f"Product '{item['slug']}' is no longer available")
            if not product.in_stock:
                raise ValidationError(f"'{product.name}' is currently out of stock")
            cart_items.append({"product": product, "quantity": item["quantity"]})

        user = None
        if request.user and request.user.is_authenticated:
            user = select_profile_by_user(request.user)

        # Order is created as `pending` — it only becomes `paid` once the PayPal capture
        # succeeds (via the redirect-back confirm call or a webhook, whichever lands first).
        order = create_order(customer_data=data, cart_items=cart_items, user=user)
        confirm_url = f"{settings.FRONTEND_URL}/shop/payment-confirmation?order={order.code}"
        try:
            payment = start_order_payment(
                order, return_url=confirm_url, cancel_url=f"{confirm_url}&cancelled=1"
            )
        except Exception:
            order.status = OrderStatusEnum.FAILED
            order.save(update_fields=["status", "updated_at"])
            raise

        return self.generic_response(
            {"order": OrderSerializer(order).data, "payment": payment},
            status_code=status.HTTP_201_CREATED,
        )


class VerifyOrderPaymentView(BaseNoAuthViewSet):
    serializer_class = VerifyPaymentSerializer

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.serializer_class)
        order = confirm_order_payment(data["order_code"], data["paypal_order_id"])
        return self.generic_response(OrderSerializer(order).data)


class PayPalWebhookView(BaseNoAuthViewSet):
    def post(self, request, *args, **kwargs):
        # Read the raw bytes before DRF parses them — PayPal's signature check needs the
        # body exactly as sent.
        raw_body = request.body
        if not verify_webhook_signature(request.headers, raw_body):
            raise WebhookException("Invalid signature")

        payload = request.data
        event_type = payload.get("event_type")
        resource = payload.get("resource") or {}
        try:
            if event_type == "CHECKOUT.ORDER.APPROVED" and resource.get("id"):
                handle_paypal_order_approved(resource["id"])
            elif event_type in (
                "PAYMENT.CAPTURE.COMPLETED",
                "PAYMENT.CAPTURE.DENIED",
                "PAYMENT.CAPTURE.DECLINED",
            ):
                handle_paypal_capture_event(event_type, resource)
        except Exception as ex:
            # Answer non-2xx so PayPal retries the delivery later.
            logger.error(f"PayPal webhook {event_type} ({payload.get('id')}) failed: {ex}")
            raise WebhookException("Webhook processing failed")

        return self.generic_response({"status": "success"})


class OrderDetailView(BaseNoAuthViewSet):
    serializer_class = OrderSerializer

    def get(self, request, code, *args, **kwargs):
        order = select_order_by_code(code)
        if not order:
            raise ObjectNotFoundException("Order not found")
        return self.generic_response(self.serializer_class(order).data)


class MyOrdersView(AuthenticatedGenericAPIView):
    list_read_serializer = OrderSerializer

    def get_queryset(self):
        profile = select_profile_by_user(self.request.user)
        return filter_orders_by_user(profile)

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)


class AdminOrderListView(SuperAdminGenericAPIView):
    list_read_serializer = OrderAdminSerializer
    filterset_fields = ["status"]

    def get_queryset(self):
        return Order.objects.all().prefetch_related("items__product").order_by("-created_at")

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)


AdminCategoryListView, AdminCategoryDetailView = admin_crud_views(
    queryset=Category.objects.order_by("order", "name"),
    serializer=CategoryAdminSerializer,
    label="Category",
    filterset_fields=["is_active"],
    search_fields=["name"],
)


class AdminOrderStatusView(SuperAdminGenericAPIView):
    """Admin marks a paid order fulfilled (shipped), or cancels an order."""

    serializer_class = OrderStatusUpdateSerializer

    def get_queryset(self):
        return Order.objects.all()

    def patch(self, request, *args, **kwargs):
        order = self.get_object()
        new_status = self.validate_serializer_data(self.serializer_class)["status"]
        if new_status == OrderStatusEnum.FULFILLED and order.status != OrderStatusEnum.PAID:
            raise ValidationError("Only paid orders can be marked as fulfilled.")
        if order.status == OrderStatusEnum.FULFILLED and new_status == OrderStatusEnum.CANCELLED:
            raise ValidationError("This order has already been fulfilled.")
        order.status = new_status
        order.save(update_fields=["status", "updated_at"])
        return self.generic_response(
            {"message": f"Order marked as {new_status}", "order": OrderAdminSerializer(order).data}
        )
