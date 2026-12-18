from django.contrib import admin

from apps.events.models import Event


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    search_fields = ["title", "code"]
    list_display = ("title", "code", "status", "date", "is_active")
    list_filter = ["status", "is_active"]
    list_per_page = 100
