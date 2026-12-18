from django.db import models

from apps.shop.enums import OrderStatusEnum
from apps.user.models import UserProfile
from services.utils.abstracts import BaseModel
from services.utils.utility import db_code_generator


def generate_order_code():
    return db_code_generator(model_name="shop.Order", prefix="ORD")


class Category(BaseModel):
    """Haircare, Wigs & Extensions, Beauty, Skincare, Body & Wellness, Nails, Accessories..."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class Product(BaseModel):
    slug = models.SlugField(max_length=180, unique=True)
    name = models.CharField(max_length=200)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    price = models.DecimalField(max_digits=8, decimal_places=2)
    badge = models.CharField(max_length=60, blank=True, help_text="e.g. 'Best seller', 'New'")
    image = models.URLField(max_length=500, null=True, blank=True)
    description = models.TextField(blank=True)
    features = models.JSONField(default=list, blank=True, help_text="List of bullet-point strings")
    in_stock = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class Order(BaseModel):
    code = models.CharField(max_length=30, unique=True, default=generate_order_code)
    user = models.ForeignKey(
        UserProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders"
    )
    customer_name = models.CharField(max_length=150)
    customer_email = models.EmailField()
    customer_phone = models.CharField(max_length=30, blank=True)

    shipping_address = models.TextField(blank=True)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    total = models.DecimalField(max_digits=10, decimal_places=2)

    status = models.CharField(
        max_length=20, choices=OrderStatusEnum.choices(), default=OrderStatusEnum.PENDING
    )

    # PayPal — `code` above is sent to PayPal as custom_id/invoice_id, so orders can be matched
    # both ways. paypal_order_id is set when checkout starts; paypal_capture_id once paid.
    paypal_order_id = models.CharField(max_length=64, blank=True, null=True, db_index=True)
    paypal_capture_id = models.CharField(max_length=64, blank=True, null=True)
    payment_method = models.CharField(max_length=50, blank=True, help_text="e.g. 'paypal', 'card'")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} — {self.customer_name}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=8, decimal_places=2, help_text="Price at time of order")

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

    @property
    def line_total(self):
        return self.quantity * self.unit_price
