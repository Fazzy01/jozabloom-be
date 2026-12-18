from django.db import models

from services.utils.abstracts import BaseModel
from services.utils.utility import db_code_generator


def generate_course_code():
    return db_code_generator(model_name="academy.Course", prefix="CRS")


def generate_enrolment_code():
    return db_code_generator(model_name="academy.Enrolment", prefix="ENR")


class Educator(BaseModel):
    name = models.CharField(max_length=120)
    speciality = models.CharField(max_length=200, blank=True)
    image = models.URLField(max_length=500, null=True, blank=True)
    bio = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name


class Course(BaseModel):
    code = models.CharField(max_length=30, unique=True, default=generate_course_code)
    title = models.CharField(max_length=200)
    type = models.CharField(max_length=60, help_text="e.g. Workshop, Masterclass, Programme")
    level = models.CharField(max_length=60, blank=True, help_text="e.g. Beginner, Advanced")
    description = models.TextField(blank=True)
    educator = models.ForeignKey(
        Educator, on_delete=models.SET_NULL, null=True, blank=True, related_name="courses"
    )
    date = models.DateField(null=True, blank=True)
    location = models.CharField(max_length=200, blank=True)
    duration = models.CharField(max_length=100, blank=True, help_text="e.g. '2 days', '4 weeks'")
    price = models.DecimalField(max_digits=8, decimal_places=2)
    requirements = models.TextField(blank=True)
    image = models.URLField(max_length=500, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["date", "-created_at"]

    def __str__(self):
        return self.title


class Enrolment(BaseModel):
    code = models.CharField(max_length=30, unique=True, default=generate_enrolment_code)
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="enrolments")
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.full_name} — {self.course.title}"
