from django.contrib import admin

from apps.user.models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    search_fields = ["code", "first_name", "last_name", "email"]
    list_display = ("code", "get_full_name", "email", "role", "is_email_verified", "created_at")
    list_filter = ["role", "is_email_verified"]
    list_per_page = 100
