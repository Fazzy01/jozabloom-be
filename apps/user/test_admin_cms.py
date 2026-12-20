"""
Admin dashboard CMS endpoints: professionals, educators, shop categories, journal, careers,
order/booking status and image uploads.

Run: pytest apps/user/test_admin_cms.py
"""
import io
from datetime import date, time, timedelta
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from apps.careers.models import JobApplication, Vacancy
from apps.salon.models import Booking, ServiceCategory
from apps.shop.models import Category, Order, Product

API = "/api/v1"


@pytest.fixture
def admin(db, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    client = APIClient()
    client.force_authenticate(User.objects.create_superuser("boss", "boss@example.com", "pw-Long-enough-1"))
    return client


@pytest.fixture
def customer(db):
    client = APIClient()
    client.force_authenticate(User.objects.create_user("cust", "cust@example.com", "pw-Long-enough-1"))
    return client


def png_bytes():
    buf = io.BytesIO()
    Image.new("RGB", (4, 4), "red").save(buf, format="PNG")
    return buf.getvalue()


@pytest.mark.parametrize(
    "url",
    [
        "/salon/admin/professionals/",
        "/academy/admin/educators/",
        "/shop/admin/categories/",
        "/journal/admin/articles/",
        "/careers/admin/vacancies/",
        "/careers/admin/applications/",
    ],
)
def test_customers_and_anonymous_are_refused(customer, url):
    assert customer.get(API + url).status_code == 403
    assert APIClient().get(API + url).status_code == 401


def test_professional_crud_and_public_listing(admin):
    r = admin.post(f"{API}/salon/admin/professionals/", {"name": "Amaka", "role": "Senior Stylist"}, format="json")
    assert r.status_code == 201, r.data
    pk = r.data["item"]["id"]

    public = APIClient().get(f"{API}/salon/professionals/").data
    assert "Amaka" in [p["name"] for p in public]

    admin.patch(f"{API}/salon/admin/professionals/{pk}/", {"is_active": False}, format="json")
    public = APIClient().get(f"{API}/salon/professionals/").data
    assert "Amaka" not in [p["name"] for p in public]

    assert admin.delete(f"{API}/salon/admin/professionals/{pk}/").status_code == 204


def test_educator_crud(admin):
    r = admin.post(f"{API}/academy/admin/educators/", {"name": "Dr Ife", "speciality": "Trichology"}, format="json")
    assert r.status_code == 201
    assert r.data["item"]["course_count"] == 0
    listed = admin.get(f"{API}/academy/admin/educators/?search=Ife").data
    assert listed["total"] == 1


def test_category_slug_is_generated_and_protected_delete(admin):
    r = admin.post(f"{API}/shop/admin/categories/", {"name": "Hair Tools & Kits"}, format="json")
    assert r.status_code == 201
    assert r.data["item"]["slug"] == "hair-tools-kits"
    r2 = admin.post(f"{API}/shop/admin/categories/", {"name": "Hair Tools & Kits!"}, format="json")
    assert r2.data["item"]["slug"] == "hair-tools-kits-2"

    category = Category.objects.get(slug="hair-tools-kits")
    Product.objects.create(slug="comb", name="Comb", category=category, price=Decimal("3.00"))
    r = admin.delete(f"{API}/shop/admin/categories/{category.pk}/")
    assert r.status_code == 400
    assert "deactivate" in r.data["message"]


def test_article_defaults_and_public_listing(admin):
    r = admin.post(f"{API}/journal/admin/articles/", {"title": "Caring for Locs", "content": "Body"}, format="json")
    assert r.status_code == 201, r.data
    assert r.data["item"]["slug"] == "caring-for-locs"
    assert r.data["item"]["published_at"] == date.today().isoformat()
    detail = APIClient().get(f"{API}/journal/articles/caring-for-locs/")
    assert detail.status_code == 200 and detail.data["content"] == "Body"


def test_vacancy_and_applications_with_private_cv(admin):
    closing = (date.today() + timedelta(days=10)).isoformat()
    r = admin.post(
        f"{API}/careers/admin/vacancies/",
        {"title": "Nail Tech", "location": "London", "hours": "Part-time", "closing_date": closing},
        format="json",
    )
    assert r.status_code == 201, r.data
    vacancy = Vacancy.objects.get(pk=r.data["item"]["id"])

    apply = APIClient().post(
        f"{API}/careers/applications/",
        {
            "vacancy": vacancy.pk,
            "full_name": "Tola",
            "email": "tola@example.com",
            "cv": SimpleUploadedFile("tola-cv.pdf", b"%PDF-1.4 cv", content_type="application/pdf"),
        },
        format="multipart",
    )
    assert apply.status_code == 201, apply.data

    listed = admin.get(f"{API}/careers/admin/applications/?vacancy={vacancy.pk}").data
    assert listed["total"] == 1 and listed["results"][0]["has_cv"] is True

    app_id = JobApplication.objects.get().pk
    cv = admin.get(f"{API}/careers/admin/applications/{app_id}/cv/")
    assert cv.status_code == 200
    assert b"".join(cv.streaming_content) == b"%PDF-1.4 cv"
    assert "attachment" in cv["Content-Disposition"]


def test_order_status_rules(admin):
    order = Order.objects.create(customer_name="A", customer_email="a@example.com", subtotal=10, total=10)
    url = f"{API}/shop/admin/orders/{order.pk}/"

    r = admin.patch(url, {"status": "fulfilled"}, format="json")
    assert r.status_code == 400  # still pending — not paid

    order.status = "paid"
    order.save()
    assert admin.patch(url, {"status": "fulfilled"}, format="json").data["order"]["status"] == "fulfilled"
    assert admin.patch(url, {"status": "cancelled"}, format="json").status_code == 400
    assert admin.patch(url, {"status": "paid"}, format="json").status_code == 400  # not settable by hand


def test_booking_status_update(admin):
    category = ServiceCategory.objects.create(key="hair", title="Hair")
    booking = Booking.objects.create(
        customer_name="B", customer_email="b@example.com", category=category, date=date.today(), time=time(10)
    )
    r = admin.patch(f"{API}/salon/admin/bookings/{booking.pk}/", {"status": "confirmed"}, format="json")
    assert r.status_code == 200 and r.data["booking"]["status"] == "confirmed"


def test_image_upload_accepts_real_images_only(admin, customer):
    url = f"{API}/user/admin/uploads/"
    r = admin.post(url, {"image": SimpleUploadedFile("photo.png", png_bytes(), content_type="image/png")}, format="multipart")
    assert r.status_code == 201, r.data
    assert r.data["url"].startswith("http://testserver/media/uploads/") and r.data["url"].endswith(".png")

    fake = SimpleUploadedFile("photo.jpg", b"not an image", content_type="image/jpeg")
    assert admin.post(url, {"image": fake}, format="multipart").status_code == 400

    svg = SimpleUploadedFile("x.svg", b"<svg onload='alert(1)'/>", content_type="image/svg+xml")
    assert admin.post(url, {"image": svg}, format="multipart").status_code == 400

    ok = SimpleUploadedFile("p.png", png_bytes(), content_type="image/png")
    assert customer.post(url, {"image": ok}, format="multipart").status_code == 403


def _vacancy(days=10):
    return Vacancy.objects.create(
        title="Stylist", location="London", hours="Full-time", closing_date=date.today() + timedelta(days=days)
    )


def _apply(vacancy, name="cv.pdf", content=b"%PDF cv"):
    return APIClient().post(
        f"{API}/careers/applications/",
        {"vacancy": vacancy.pk, "full_name": "A", "email": "a@example.com", "cv": SimpleUploadedFile(name, content)},
        format="multipart",
    )


def test_cv_must_be_pdf_or_word(admin):
    vacancy = _vacancy()
    assert _apply(vacancy, "cv.docx").status_code == 201
    assert _apply(vacancy, "cv.exe", b"MZ").status_code == 400
    assert _apply(vacancy, "cv.html", b"<script>").status_code == 400
    assert _apply(vacancy, "big.pdf", b"0" * (5 * 1024 * 1024 + 1)).status_code == 400


def test_cannot_apply_after_closing_date(admin):
    assert _apply(_vacancy(days=-1)).status_code == 400


def test_hair_specialism_crud(admin):
    r = admin.post(f"{API}/salon/admin/hair-subcategories/", {"name": "Locs"}, format="json")
    assert r.status_code == 201
    assert "Locs" in [h["name"] for h in APIClient().get(f"{API}/salon/hair-subcategories/").data]


def test_booking_links_chosen_professional(admin):
    from apps.salon.models import Professional

    ServiceCategory.objects.create(key="hair", title="Hair")
    pro = Professional.objects.create(name="Kemi", role="Stylist")
    r = APIClient().post(
        f"{API}/salon/bookings/",
        {
            "customer_name": "C",
            "customer_email": "c@example.com",
            "category": "hair",
            "professional": pro.pk,
            "date": (date.today() + timedelta(days=2)).isoformat(),
            "time": "11:00",
        },
        format="json",
    )
    assert r.status_code == 201, r.data
    assert Booking.objects.get().professional == pro


def _upload(admin, size=(4, 4)):
    buf = io.BytesIO()
    Image.new("RGB", size, "red").save(buf, format="JPEG")
    r = admin.post(
        f"{API}/user/admin/uploads/",
        {"image": SimpleUploadedFile("p.jpg", buf.getvalue(), content_type="image/jpeg")},
        format="multipart",
    )
    assert r.status_code == 201, r.data
    return r.data["url"]


def _stored(url, settings):
    from services.utils.uploads import upload_path

    return (settings.MEDIA_ROOT / upload_path(url)).exists()


def test_large_uploads_are_scaled_down(admin, settings):
    from services.utils.uploads import upload_path

    url = _upload(admin, size=(4000, 1000))
    with Image.open(settings.MEDIA_ROOT / upload_path(url)) as img:
        assert img.size == (2000, 500)


def test_replaced_or_deleted_images_are_removed_from_disk(admin, settings, django_capture_on_commit_callbacks):
    category = Category.objects.create(name="Hair", slug="hair")
    first, second = _upload(admin), _upload(admin)
    product = Product.objects.create(name="Wig", slug="wig", category=category, price=Decimal("10"), image=first)

    with django_capture_on_commit_callbacks(execute=True):
        product.image = second
        product.save()
    assert not _stored(first, settings) and _stored(second, settings)

    # Still used by another record: kept.
    other = Product.objects.create(name="Wig 2", slug="wig-2", category=category, price=Decimal("10"), image=second)
    with django_capture_on_commit_callbacks(execute=True):
        product.delete()
    assert _stored(second, settings)

    with django_capture_on_commit_callbacks(execute=True):
        other.delete()
    assert not _stored(second, settings)

    # Links to other sites are never touched.
    with django_capture_on_commit_callbacks(execute=True):
        Product.objects.create(
            name="Ext", slug="ext", category=category, price=Decimal("1"), image="https://cdn.example.com/a.jpg"
        ).delete()


def test_cleanup_command_removes_only_unused_old_uploads(admin, settings):
    from django.core.management import call_command

    category = Category.objects.create(name="Hair", slug="hair")
    used, unused = _upload(admin), _upload(admin)
    Product.objects.create(name="Wig", slug="wig", category=category, price=Decimal("10"), image=used)

    call_command("cleanup_uploads", min_age_hours=0, stdout=io.StringIO())
    assert _stored(used, settings) and not _stored(unused, settings)


def test_deleting_a_product_with_orders_hides_it_instead(admin):
    category = Category.objects.create(name="Hair", slug="hair")
    sold = Product.objects.create(name="Wig", slug="wig", category=category, price=Decimal("10"))
    unsold = Product.objects.create(name="Comb", slug="comb", category=category, price=Decimal("2"))
    order = Order.objects.create(customer_name="A", customer_email="a@example.com", subtotal=10, total=10)
    order.items.create(product=sold, quantity=1, unit_price=Decimal("10"))

    r = admin.delete(f"{API}/shop/admin/products/{sold.pk}/")
    assert r.status_code == 200 and r.data["deactivated"] is True
    sold.refresh_from_db()
    assert sold.is_active is False

    assert admin.delete(f"{API}/shop/admin/products/{unsold.pk}/").status_code == 204
    assert not Product.objects.filter(pk=unsold.pk).exists()
