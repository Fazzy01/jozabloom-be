from django.db import models

from apps.salon.enums import BookingStatusEnum
from apps.user.models import UserProfile
from services.utils.abstracts import BaseModel
from services.utils.utility import db_code_generator


def generate_booking_code():
    return db_code_generator(model_name="salon.Booking", prefix="BKG")


class ServiceCategory(BaseModel):
    """Top-level service groups shown on the Salon & Spa page (Hair, Nails, Beauty, Spa & Wellness...)."""

    key = models.SlugField(max_length=60, unique=True)
    title = models.CharField(max_length=120)
    description = models.CharField(max_length=255, blank=True)
    icon = models.CharField(max_length=60, blank=True, help_text="lucide-react icon name, e.g. 'scissors'")
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "title"]
        verbose_name_plural = "Service categories"

    def __str__(self):
        return self.title


class HairSubcategory(BaseModel):
    """e.g. Afro & textured hair, Braids/protective styling, Wigs/weaves/extensions..."""

    name = models.CharField(max_length=120)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name


class Professional(BaseModel):
    """A stylist / therapist shown under "Our Professionals"."""

    name = models.CharField(max_length=120)
    role = models.CharField(max_length=120, help_text="e.g. Senior Stylist — Afro & Textured Hair")
    image = models.URLField(max_length=500, null=True, blank=True)
    bio = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name


class PriceListItem(BaseModel):
    """A single row on the public price list."""

    category = models.ForeignKey(
        ServiceCategory, on_delete=models.CASCADE, related_name="price_list_items"
    )
    service = models.CharField(max_length=150)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["category__order", "order", "service"]

    def __str__(self):
        return f"{self.service} — £{self.price}"


class Booking(BaseModel):
    """An appointment request from the 3-step Book Now flow (service → professional → date/time)."""

    code = models.CharField(max_length=30, unique=True, default=generate_booking_code)
    user = models.ForeignKey(
        UserProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name="bookings"
    )
    customer_name = models.CharField(max_length=150)
    customer_email = models.EmailField()
    customer_phone = models.CharField(max_length=30, blank=True)

    category = models.ForeignKey(ServiceCategory, on_delete=models.PROTECT, related_name="bookings")
    professional = models.ForeignKey(
        Professional, on_delete=models.SET_NULL, null=True, blank=True, related_name="bookings"
    )
    date = models.DateField()
    time = models.TimeField()
    notes = models.TextField(blank=True)

    status = models.CharField(
        max_length=20, choices=BookingStatusEnum.choices(), default=BookingStatusEnum.PENDING
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} — {self.customer_name} ({self.date})"
