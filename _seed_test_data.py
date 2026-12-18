import datetime
import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from apps.academy.models import Course, Educator
from apps.careers.models import Vacancy
from apps.events.models import Event
from apps.journal.models import Article
from apps.salon.models import PriceListItem, Professional, ServiceCategory
from apps.shop.models import Category, Product

cat, _ = ServiceCategory.objects.get_or_create(
    key="hair", defaults={"title": "Hair", "description": "Hair services"}
)
pro, _ = Professional.objects.get_or_create(name="Ada Test", defaults={"role": "Senior Stylist"})
PriceListItem.objects.get_or_create(
    category=cat, service="Wash & Blow Dry", defaults={"price": 45}
)

shop_cat, _ = Category.objects.get_or_create(name="Haircare", defaults={"slug": "haircare"})
product, _ = Product.objects.get_or_create(
    slug="test-shampoo",
    defaults={"name": "Test Shampoo", "category": shop_cat, "price": 12.50, "in_stock": True},
)

educator, _ = Educator.objects.get_or_create(name="Test Educator")
course, _ = Course.objects.get_or_create(
    title="Test Course",
    defaults={"type": "Workshop", "price": 99, "educator": educator},
)

Event.objects.get_or_create(
    title="Test Upcoming Event", defaults={"status": "confirmed", "date": "22 Mar 2027"}
)
Event.objects.get_or_create(
    title="Test Past Event", defaults={"status": "past", "date": "22 Mar 2020"}
)
Event.objects.get_or_create(
    title="Test Concept Event", defaults={"status": "concept"}
)

Article.objects.get_or_create(
    slug="test-article",
    defaults={"title": "Test Article", "published_at": datetime.date.today()},
)

Vacancy.objects.get_or_create(
    title="Test Vacancy",
    defaults={
        "location": "London",
        "hours": "Full-time",
        "closing_date": datetime.date.today() + datetime.timedelta(days=30),
    },
)

print("SEED_OK")
print("category_key=", cat.key)
print("professional_id=", pro.id)
print("product_slug=", product.slug)
print("course_code=", course.code)
print("article_slug=", "test-article")
print("vacancy_id=", Vacancy.objects.get(title="Test Vacancy").id)
