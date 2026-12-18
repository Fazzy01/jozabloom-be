from apps.shop.models import Category, Order, Product


def filter_categories(**kwargs):
    return Category.objects.filter(is_active=True, **kwargs)


def filter_products(**kwargs):
    return Product.objects.filter(is_active=True, **kwargs).select_related("category")


def select_product_by_slug(slug):
    return Product.objects.filter(slug=slug, is_active=True).first()


def filter_orders_by_user(user):
    return Order.objects.filter(user=user).prefetch_related("items")


def select_order_by_code(code):
    return Order.objects.filter(code=code).prefetch_related("items").first()
