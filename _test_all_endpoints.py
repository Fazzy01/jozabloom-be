import io
import os
import random
import string

import django
import requests

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from apps.identity.models import AuthToken  # noqa: E402

BASE = "http://127.0.0.1:8000/api/v1"
results = []


def rand_email():
    return f"test.{''.join(random.choices(string.ascii_lowercase, k=8))}@example.com"


def record(name, resp, expect):
    ok = resp.status_code == expect
    results.append((ok, name, resp.status_code, expect, resp.text[:300]))
    print(f"{'OK ' if ok else 'FAIL'} [{resp.status_code} expect {expect}] {name}")
    if not ok:
        print("     ", resp.text[:300])


# ---- identity + user flow ----
email = rand_email()
password = "SuperSecret123!"

r = requests.post(
    f"{BASE}/identity/register/",
    json={"first_name": "Test", "last_name": "User", "email": email, "password": password},
)
record("POST identity/register/", r, 201)

otp = AuthToken.objects.filter(user__email=email, type="email_verification").order_by("-id").first().token

r = requests.post(f"{BASE}/identity/email/confirmation/", json={"otp": otp})
record("POST identity/email/confirmation/", r, 200)

r = requests.post(f"{BASE}/identity/email/resend/", json={"email": rand_email()})
record("POST identity/email/resend/ (unknown email -> 404)", r, 404)

r = requests.post(f"{BASE}/identity/login/", json={"email": email, "password": password})
record("POST identity/login/", r, 200)
access = r.json()["token"]["access"]
headers = {"Authorization": f"Bearer {access}"}

r = requests.post(f"{BASE}/identity/password/forgot/", json={"email": email})
record("POST identity/password/forgot/", r, 200)

reset_otp = AuthToken.objects.filter(user__email=email, type="reset_token").order_by("-id").first().token
r = requests.post(f"{BASE}/identity/password/verify-otp/", json={"otp": reset_otp})
record("POST identity/password/verify-otp/", r, 200)
reset_token = r.json()["token"]

r = requests.post(
    f"{BASE}/identity/password/reset/", json={"token": reset_token, "password": "NewSecret456!"}
)
record("POST identity/password/reset/", r, 200)

r = requests.post(f"{BASE}/identity/login/", json={"email": email, "password": "NewSecret456!"})
record("POST identity/login/ (with new password)", r, 200)
access = r.json()["token"]["access"]
headers = {"Authorization": f"Bearer {access}"}

r = requests.get(f"{BASE}/user/profile/", headers=headers)
record("GET user/profile/", r, 200)

r = requests.patch(f"{BASE}/user/profile/", json={"first_name": "Updated"}, headers=headers)
record("PATCH user/profile/", r, 200)

r = requests.get(f"{BASE}/user/profile/")
record("GET user/profile/ (no auth -> 401)", r, 401)

# ---- salon ----
r = requests.get(f"{BASE}/salon/categories/")
record("GET salon/categories/", r, 200)
r = requests.get(f"{BASE}/salon/hair-subcategories/")
record("GET salon/hair-subcategories/", r, 200)
r = requests.get(f"{BASE}/salon/professionals/")
record("GET salon/professionals/", r, 200)
r = requests.get(f"{BASE}/salon/price-list/")
record("GET salon/price-list/", r, 200)

r = requests.post(
    f"{BASE}/salon/bookings/",
    json={
        "customer_name": "Test User",
        "customer_email": email,
        "customer_phone": "07000000000",
        "category": "hair",
        "date": "2027-01-15",
        "time": "10:30:00",
        "notes": "Test booking",
    },
)
record("POST salon/bookings/", r, 201)

# ---- shop ----
r = requests.get(f"{BASE}/shop/categories/")
record("GET shop/categories/", r, 200)
r = requests.get(f"{BASE}/shop/products/")
record("GET shop/products/", r, 200)
r = requests.get(f"{BASE}/shop/products/test-shampoo/")
record("GET shop/products/test-shampoo/", r, 200)
r = requests.get(f"{BASE}/shop/products/does-not-exist/")
record("GET shop/products/does-not-exist/ (-> 404)", r, 404)

r = requests.post(
    f"{BASE}/shop/orders/",
    json={
        "customer_name": "Test User",
        "customer_email": email,
        "shipping_address": "1 Test Street",
        "items": [{"slug": "test-shampoo", "quantity": 2}],
    },
)
record("POST shop/orders/", r, 201)
order_code = r.json().get("code")

r = requests.get(f"{BASE}/shop/orders/{order_code}/")
record("GET shop/orders/<code>/", r, 200)

r = requests.get(f"{BASE}/shop/orders/mine/", headers=headers)
record("GET shop/orders/mine/", r, 200)

r = requests.get(f"{BASE}/shop/orders/mine/")
record("GET shop/orders/mine/ (no auth -> 401)", r, 401)

# ---- academy ----
r = requests.get(f"{BASE}/academy/courses/")
record("GET academy/courses/", r, 200)
courses = r.json()
course_code = None
items = courses.get("results", courses) if isinstance(courses, dict) else courses
if items:
    course_code = items[0]["code"]

if course_code:
    r = requests.get(f"{BASE}/academy/courses/{course_code}/")
    record("GET academy/courses/<code>/", r, 200)

r = requests.get(f"{BASE}/academy/educators/")
record("GET academy/educators/", r, 200)

if course_code:
    r = requests.post(
        f"{BASE}/academy/enrolments/",
        json={"course": course_code, "full_name": "Test User", "email": email},
    )
    record("POST academy/enrolments/", r, 201)

# ---- events ----
r = requests.get(f"{BASE}/events/upcoming/")
record("GET events/upcoming/", r, 200)
r = requests.get(f"{BASE}/events/past/")
record("GET events/past/", r, 200)
r = requests.get(f"{BASE}/events/concepts/")
record("GET events/concepts/", r, 200)

# ---- journal ----
r = requests.get(f"{BASE}/journal/articles/")
record("GET journal/articles/", r, 200)
r = requests.get(f"{BASE}/journal/articles/test-article/")
record("GET journal/articles/test-article/", r, 200)
r = requests.get(f"{BASE}/journal/articles/does-not-exist/")
record("GET journal/articles/does-not-exist/ (-> 404)", r, 404)

# ---- careers ----
r = requests.get(f"{BASE}/careers/vacancies/")
record("GET careers/vacancies/", r, 200)
vacancies = r.json()
vac_items = vacancies.get("results", vacancies) if isinstance(vacancies, dict) else vacancies
vacancy_id = vac_items[0]["id"] if vac_items else None

if vacancy_id:
    cv_file = io.BytesIO(b"%PDF-1.4 fake cv content")
    cv_file.name = "cv.pdf"
    r = requests.post(
        f"{BASE}/careers/applications/",
        data={
            "vacancy": vacancy_id,
            "full_name": "Test User",
            "email": email,
            "cover_note": "I would love to work here",
        },
        files={"cv": ("cv.pdf", cv_file, "application/pdf")},
    )
    record("POST careers/applications/", r, 201)

# ---- admin + health check ----
r = requests.get("http://127.0.0.1:8000/")
record("GET / (health check)", r, 200)
r = requests.get("http://127.0.0.1:8000/admin/login/")
record("GET /admin/login/", r, 200)

print("\n==== SUMMARY ====")
passed = sum(1 for ok, *_ in results if ok)
print(f"{passed}/{len(results)} passed")
for ok, name, code, expect, body in results:
    if not ok:
        print(f"FAILED: {name} -> got {code}, expected {expect}: {body}")
