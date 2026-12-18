from django.contrib import admin

from apps.shop.models import Category, Order, OrderItem, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    search_fields = ["name"]
    list_display = ("name", "slug", "order", "is_active")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    search_fields = ["name", "slug"]
    list_display = ("name", "category", "price", "badge", "in_stock", "is_active")
    list_filter = ["category", "in_stock", "is_active"]
    prepopulated_fields = {"slug": ("name",)}
    list_per_page = 100


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ["product", "quantity", "unit_price"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    search_fields = ["code", "customer_name", "customer_email", "paypal_order_id", "paypal_capture_id"]
    list_display = ("code", "customer_name", "total", "status", "payment_method", "created_at")
    readonly_fields = ["paypal_order_id", "paypal_capture_id", "payment_method"]
    list_filter = ["status"]
    inlines = [OrderItemInline]
    list_per_page = 100
