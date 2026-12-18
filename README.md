# JOZA Bloom API

Django REST backend for [jozabloom.com](https://jozabloom.com) — Salon & Spa bookings, the
Marketplace (shop), Academy, Creative & Events, the Journal, and Careers, all behind one API
consumed by `joza-bloom-fe`.

## Architecture

Each domain lives in its own app under `apps/`, split into thin layers:

| File | Responsibility |
|---|---|
| `models.py` | DB schema |
| `selector.py` | read queries (never mutates) |
| `action.py` | writes / side effects (emails, state changes) |
| `serializer.py` | request/response shape |
| `views.py` | HTTP glue only — no business logic |
| `urls.py` | routes for that app |

Shared infrastructure lives in `services/utils/`:

- `base.py` — view base classes. `BaseNoAuthViewSet` for public endpoints,
  `AuthenticatedGenericAPIView` for logged-in users, `AdminGenericAPIView` for staff-only CMS
  endpoints (search/filter/ordering/pagination built in).
- `pagination.py`, `validation.py`, `mailer.py`, `enums.py`, `utility.py`, `abstracts.py` —
  self-explanatory.

## Apps

- **identity** — JWT auth: register, login, email verification (OTP), password reset (OTP).
- **user** — `UserProfile` (customer / staff / super_admin roles), `/user/profile/`.
- **salon** — service categories, hair subcategories, professionals, price list, bookings.
- **shop** — categories, products, orders, PayPal checkout (see "Payments" below).
- **academy** — courses, educators, enrolments.
- **events** — one `Event` model with a `status` (confirmed / planned / past / concept) that
  decides which section of the Creative & Events page it appears in.
- **journal** — blog articles.
- **careers** — vacancies + job applications (CV upload).

## Local setup

```bash
python -m venv venv
source venv/Scripts/activate        # or venv/bin/activate on macOS/Linux
pip install -r requirements.txt

cp env_sample .env                  # fill in SECRET_KEY, DB creds, etc.
python manage.py migrate
python manage.py runserver
```

API is served under `/api/v1/…`, e.g. `/api/v1/shop/products/`. Django admin is at `/admin/`.

Setting `DJANGO_SUPERUSER_USERNAME` / `_EMAIL` / `_PASSWORD` in `.env` auto-creates a superuser
on `migrate`/`runserver` if one doesn't exist yet — convenient for local dev and first deploy.

## Background tasks (email)

Emails (OTP codes, booking/order confirmations) are sent via Celery so they never block a
request. That needs Redis running locally:

```bash
celery -A config worker -l info
```

If Redis isn't reachable, `queue_email()` (`apps/user/tasks.py`) sends the email directly in
the request instead (a few seconds slower), so OTPs and confirmations are never dropped.
Failures are logged and never break registration/booking/checkout requests.

## Deployment

Production runs on one Google Cloud VM (Nginx, Gunicorn, PostgreSQL, Redis, Celery). Step by
step: [deploy/DEPLOY.md](deploy/DEPLOY.md). With `DEBUG=0`, HTTPS redirects, secure cookies and
HSTS switch on automatically.

## Payments (PayPal)

Marketplace checkout uses PayPal Checkout (Orders v2 API, GBP) — `services/paypal.py`.

1. `POST /shop/orders/` creates a `pending` order and a PayPal order, and returns
   `payment.approve_url`; the frontend sends the browser there.
2. The customer pays with PayPal or a card; PayPal redirects back to
   `/shop/payment-confirmation?order=<code>&token=<paypal order id>` (or `&cancelled=1`).
3. The frontend calls `POST /shop/orders/verify-payment/` → the backend **captures** the
   payment (no money is taken before this), checks the amount, and marks the order `paid`.
4. `POST /shop/paypal-webhook/` is the backup for customers who never come back: it captures
   on `CHECKOUT.ORDER.APPROVED` and reconciles `PAYMENT.CAPTURE.COMPLETED/DENIED/DECLINED`.
   Every webhook's signature is verified with PayPal before anything is applied.

Config (`.env`): `PAYPAL_MODE` (`sandbox` / `live`), `PAYPAL_CLIENT_ID`,
`PAYPAL_CLIENT_SECRET`, `PAYPAL_WEBHOOK_ID`. Get credentials from developer.paypal.com →
Apps & Credentials, then add a webhook in the same app pointing at
`<BASE_URL>/api/v1/shop/paypal-webhook/` with the four events above, and copy its ID.

Tests (PayPal mocked, no credentials needed): `pytest apps/shop/test_paypal.py`.

## What's intentionally NOT done yet
- **Cart**: the frontend cart is `localStorage`-based; `POST /shop/orders/` takes a flat list
  of `{slug, quantity}` and turns it into an `Order` in one call — there's no server-side
  cart/session model.
- Seed data / fixtures for the four "doors" (salon services, shop products, courses, events)
  aren't included — add through `/admin/` or a management command.
