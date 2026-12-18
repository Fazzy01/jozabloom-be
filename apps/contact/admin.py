from django.contrib import admin

from apps.contact.models import ContactMessage


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    search_fields = ["full_name", "email", "subject", "message"]
    list_display = ("full_name", "email", "subject", "is_read", "created_at")
    list_filter = ["is_read"]
    list_per_page = 100
