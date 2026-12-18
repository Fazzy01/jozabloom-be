from django.contrib import admin

from apps.journal.models import Article


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    search_fields = ["title", "slug"]
    list_display = ("title", "published_at", "is_active")
    list_filter = ["is_active"]
    prepopulated_fields = {"slug": ("title",)}
    list_per_page = 100
