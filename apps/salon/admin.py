from django.contrib import admin

from apps.salon.models import Booking, HairSubcategory, PriceListItem, Professional, ServiceCategory


@admin.register(ServiceCategory)
class ServiceCategoryAdmin(admin.ModelAdmin):
    search_fields = ["title", "key"]
    list_display = ("title", "key", "order", "is_active")
    list_filter = ["is_active"]


@admin.register(HairSubcategory)
class HairSubcategoryAdmin(admin.ModelAdmin):
    search_fields = ["name"]
    list_display = ("name", "order", "is_active")


@admin.register(Professional)
class ProfessionalAdmin(admin.ModelAdmin):
    search_fields = ["name", "role"]
    list_display = ("name", "role", "order", "is_active")
    list_filter = ["is_active"]


@admin.register(PriceListItem)
class PriceListItemAdmin(admin.ModelAdmin):
    search_fields = ["service"]
    list_display = ("service", "category", "price", "is_active")
    list_filter = ["category", "is_active"]


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    search_fields = ["code", "customer_name", "customer_email"]
    list_display = ("code", "customer_name", "category", "professional", "date", "time", "status")
    list_filter = ["status", "category", "date"]
    list_per_page = 100
