from django.contrib import admin

from apps.identity.models import AuthToken


@admin.register(AuthToken)
class AuthTokenAdmin(admin.ModelAdmin):
    search_fields = ["type", "user__email"]
    list_display = ("token", "user", "type", "status", "expiry", "created_at")
    list_filter = ["type", "status"]
    list_per_page = 100
