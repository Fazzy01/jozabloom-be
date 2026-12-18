from apps.salon.models import Booking, HairSubcategory, PriceListItem, Professional, ServiceCategory


def filter_service_categories(**kwargs):
    return ServiceCategory.objects.filter(is_active=True, **kwargs)


def filter_hair_subcategories(**kwargs):
    return HairSubcategory.objects.filter(is_active=True, **kwargs)


def filter_professionals(**kwargs):
    return Professional.objects.filter(is_active=True, **kwargs)


def filter_price_list(**kwargs):
    return PriceListItem.objects.filter(is_active=True, **kwargs)


def select_service_category_by_key(key):
    return ServiceCategory.objects.filter(key=key, is_active=True).first()


def filter_bookings(**kwargs):
    return Booking.objects.filter(**kwargs)
