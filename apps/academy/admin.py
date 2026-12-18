from django.contrib import admin

from apps.academy.models import Course, Educator, Enrolment


@admin.register(Educator)
class EducatorAdmin(admin.ModelAdmin):
    search_fields = ["name", "speciality"]
    list_display = ("name", "speciality", "order", "is_active")


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    search_fields = ["title", "code"]
    list_display = ("title", "code", "type", "date", "price", "is_active")
    list_filter = ["type", "is_active"]
    list_per_page = 100


@admin.register(Enrolment)
class EnrolmentAdmin(admin.ModelAdmin):
    search_fields = ["code", "full_name", "email"]
    list_display = ("code", "full_name", "course", "created_at")
    list_per_page = 100
