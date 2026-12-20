from services.utils.admin_crud import admin_crud_views
from rest_framework import status

from apps.salon.action import (
    create_booking,
    delete_price_list_item,
    delete_service_category,
    update_price_list_item,
    update_service_category,
)
from apps.salon.models import Booking, HairSubcategory, PriceListItem, Professional, ServiceCategory
from apps.salon.selector import (
    filter_bookings,
    filter_hair_subcategories,
    filter_price_list,
    filter_professionals,
    filter_service_categories,
)
from apps.salon.serializer import (
    BookingAdminSerializer,
    BookingCreateSerializer,
    BookingSerializer,
    BookingStatusUpdateSerializer,
    HairSubcategoryAdminSerializer,
    ProfessionalAdminSerializer,
    HairSubcategorySerializer,
    PriceListItemAdminSerializer,
    PriceListItemCreateSerializer,
    PriceListItemSerializer,
    ProfessionalSerializer,
    ServiceCategoryAdminSerializer,
    ServiceCategoryCreateSerializer,
    ServiceCategorySerializer,
)
from services.utils.base import BaseNoAuthViewSet, SuperAdminGenericAPIView


class ServiceCategoryListView(BaseNoAuthViewSet):
    serializer_class = ServiceCategorySerializer

    def get(self, request, *args, **kwargs):
        categories = filter_service_categories()
        return self.generic_response(self.serializer_class(categories, many=True).data)


class HairSubcategoryListView(BaseNoAuthViewSet):
    serializer_class = HairSubcategorySerializer

    def get(self, request, *args, **kwargs):
        items = filter_hair_subcategories()
        return self.generic_response(self.serializer_class(items, many=True).data)


class ProfessionalListView(BaseNoAuthViewSet):
    serializer_class = ProfessionalSerializer

    def get(self, request, *args, **kwargs):
        professionals = filter_professionals()
        return self.generic_response(self.serializer_class(professionals, many=True).data)


class PriceListView(BaseNoAuthViewSet):
    serializer_class = PriceListItemSerializer

    def get(self, request, *args, **kwargs):
        items = filter_price_list()
        return self.generic_response(self.serializer_class(items, many=True).data)


class BookingCreateView(BaseNoAuthViewSet):
    serializer_class = BookingCreateSerializer

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.serializer_class)
        booking = create_booking(data)
        return self.generic_response(
            {
                "message": "Appointment requested successfully",
                "booking": BookingSerializer(booking).data,
            },
            status_code=status.HTTP_201_CREATED,
        )


class AdminBookingListView(SuperAdminGenericAPIView):
    list_read_serializer = BookingAdminSerializer
    filterset_fields = ["status", "category", "date"]

    def get_queryset(self):
        return filter_bookings().select_related("category", "professional").order_by("-created_at")

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)


class AdminServiceCategoryListCreateView(SuperAdminGenericAPIView):
    serializer_class = ServiceCategoryCreateSerializer
    list_read_serializer = ServiceCategoryAdminSerializer
    filterset_fields = ["is_active"]

    def get_queryset(self):
        return ServiceCategory.objects.all().order_by("order", "title")

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.serializer_class)
        category = ServiceCategory.objects.create(**data)
        return self.generic_response(
            {
                "message": "Service category created successfully",
                "category": ServiceCategoryAdminSerializer(category).data,
            },
            status_code=status.HTTP_201_CREATED,
        )


class AdminServiceCategoryDetailView(SuperAdminGenericAPIView):
    serializer_class = ServiceCategoryCreateSerializer
    detail_read_serializer = ServiceCategoryAdminSerializer

    def get_queryset(self):
        return ServiceCategory.objects.all()

    def patch(self, request, *args, **kwargs):
        category = self.get_object()
        data = self.validate_partial_serializer_data(self.serializer_class)
        category = update_service_category(category, data)
        return self.generic_response(
            {
                "message": "Service category updated successfully",
                "category": ServiceCategoryAdminSerializer(category).data,
            }
        )

    def delete_instance(self, instance):
        delete_service_category(instance)


class AdminPriceListItemListCreateView(SuperAdminGenericAPIView):
    serializer_class = PriceListItemCreateSerializer
    list_read_serializer = PriceListItemAdminSerializer
    filterset_fields = ["is_active"]

    def get_queryset(self):
        return PriceListItem.objects.all().select_related("category").order_by("category__order", "order")

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        data = self.validate_serializer_data(self.serializer_class)
        item = PriceListItem.objects.create(**data)
        return self.generic_response(
            {
                "message": "Price list item created successfully",
                "item": PriceListItemAdminSerializer(item).data,
            },
            status_code=status.HTTP_201_CREATED,
        )


class AdminPriceListItemDetailView(SuperAdminGenericAPIView):
    serializer_class = PriceListItemCreateSerializer
    detail_read_serializer = PriceListItemAdminSerializer

    def get_queryset(self):
        return PriceListItem.objects.all().select_related("category")

    def patch(self, request, *args, **kwargs):
        item = self.get_object()
        data = self.validate_partial_serializer_data(self.serializer_class)
        item = update_price_list_item(item, data)
        return self.generic_response(
            {
                "message": "Price list item updated successfully",
                "item": PriceListItemAdminSerializer(item).data,
            }
        )

    def delete_instance(self, instance):
        delete_price_list_item(instance)


AdminProfessionalListView, AdminProfessionalDetailView = admin_crud_views(
    queryset=Professional.objects.order_by("order", "name"),
    serializer=ProfessionalAdminSerializer,
    label="Professional",
    filterset_fields=["is_active"],
    search_fields=["name", "role"],
)


class AdminBookingStatusView(SuperAdminGenericAPIView):
    """Admin confirms, completes or cancels a booking."""

    serializer_class = BookingStatusUpdateSerializer

    def get_queryset(self):
        return Booking.objects.all()

    def patch(self, request, *args, **kwargs):
        booking = self.get_object()
        booking.status = self.validate_serializer_data(self.serializer_class)["status"]
        booking.save(update_fields=["status", "updated_at"])
        return self.generic_response(
            {"message": f"Booking marked as {booking.status}", "booking": BookingAdminSerializer(booking).data}
        )


AdminHairSubcategoryListView, AdminHairSubcategoryDetailView = admin_crud_views(
    queryset=HairSubcategory.objects.order_by("order", "name"),
    serializer=HairSubcategoryAdminSerializer,
    label="Hair specialism",
    filterset_fields=["is_active"],
    search_fields=["name"],
)
