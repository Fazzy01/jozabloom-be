from django.urls import path

from apps.salon.views import (
    AdminBookingListView,
    AdminBookingStatusView,
    AdminHairSubcategoryDetailView,
    AdminHairSubcategoryListView,
    AdminProfessionalDetailView,
    AdminProfessionalListView,
    AdminPriceListItemDetailView,
    AdminPriceListItemListCreateView,
    AdminServiceCategoryDetailView,
    AdminServiceCategoryListCreateView,
    BookingCreateView,
    HairSubcategoryListView,
    PriceListView,
    ProfessionalListView,
    ServiceCategoryListView,
)

urlpatterns = [
    path("categories/", ServiceCategoryListView.as_view()),
    path("hair-subcategories/", HairSubcategoryListView.as_view()),
    path("professionals/", ProfessionalListView.as_view()),
    path("price-list/", PriceListView.as_view()),
    path("bookings/", BookingCreateView.as_view()),
    path("admin/bookings/", AdminBookingListView.as_view()),
    path("admin/categories/", AdminServiceCategoryListCreateView.as_view()),
    path("admin/categories/<int:pk>/", AdminServiceCategoryDetailView.as_view()),
    path("admin/price-list/", AdminPriceListItemListCreateView.as_view()),
    path("admin/price-list/<int:pk>/", AdminPriceListItemDetailView.as_view()),
    path("admin/bookings/<int:pk>/", AdminBookingStatusView.as_view()),
    path("admin/professionals/", AdminProfessionalListView.as_view()),
    path("admin/hair-subcategories/", AdminHairSubcategoryListView.as_view()),
    path("admin/hair-subcategories/<int:pk>/", AdminHairSubcategoryDetailView.as_view()),
    path("admin/professionals/<int:pk>/", AdminProfessionalDetailView.as_view()),
]
