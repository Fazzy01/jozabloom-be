from django.contrib import admin

from apps.careers.models import JobApplication, Vacancy


@admin.register(Vacancy)
class VacancyAdmin(admin.ModelAdmin):
    search_fields = ["title", "location"]
    list_display = ("title", "location", "hours", "closing_date", "is_active")
    list_filter = ["is_active"]


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    search_fields = ["full_name", "email"]
    list_display = ("full_name", "vacancy", "email", "created_at")
    list_per_page = 100
