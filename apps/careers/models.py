from django.db import models

from services.utils.abstracts import BaseModel


class Vacancy(BaseModel):
    title = models.CharField(max_length=200)
    location = models.CharField(max_length=150)
    hours = models.CharField(max_length=60, help_text="e.g. Full-time, Part-time")
    description = models.TextField(blank=True)
    closing_date = models.DateField()
    application_email = models.EmailField(
        blank=True, help_text="Where applications go if not applying in-site"
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["closing_date"]
        verbose_name_plural = "Vacancies"

    def __str__(self):
        return self.title


class JobApplication(BaseModel):
    vacancy = models.ForeignKey(Vacancy, on_delete=models.CASCADE, related_name="applications")
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    cv = models.FileField(upload_to="careers/applications/")
    cover_note = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.full_name} — {self.vacancy.title}"
