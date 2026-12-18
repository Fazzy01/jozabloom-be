"""
PayPal checkout tests. PayPal's API is mocked at the HTTP layer (requests.post / requests.get
inside services.paypal), so these run without credentials or network access.

Run: pytest apps/shop/test_paypal.py
"""
import json
from decimal import Decimal
from unittest import mock

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.shop.enums import OrderStatusEnum
from apps.shop.models import Category, Order, Product

API = "/api/v1/shop"
PAYPAL_ORDER_ID = "5O190127TN364715T"


class FakeResponse:
    def __init__(self, status_code, body):
        self.status_code = status_code
        self._body = body

    def json(self):
        return self._body


class FakePayPal:
    """Routes mocked requests by URL; individual tests tweak the canned responses."""

    def __init__(self):
        self.capture_response = None
        self.get_response = None
        self.verify_status = "SUCCESS"
        self.calls = []

    def post(self, url, **kwargs):
        self.calls.append(("POST", url, kwargs))
        if url.endswith("/v1/oauth2/token"):
            return FakeResponse(200, {"access_token": "test-token", "expires_in": 32400})
        if url.endswith("/v2/checkout/orders"):
            return FakeResponse(
                201,
                {
                    "id": PAYPAL_ORDER_ID,
                    "status": "PAYER_ACTION_REQUIRED",
                    "links": [
                        {"href": "https://api.sandbox.paypal.com/v2/checkout/orders/x", "rel": "self"},
                        {
                            "href": f"https://www.sandbox.paypal.com/checkoutnow?token={PAYPAL_ORDER_ID}",
                            "rel": "payer-action",
                        },
                    ],
                },
            )
        if url.endswith("/capture"):
            return self.capture_response
        if url.endswith("/verify-webhook-signature"):
            return FakeResponse(200, {"verification_status": self.verify_status})
        raise AssertionError(f"Unexpected POST {url}")

    def get(self, url, **kwargs):
        self.calls.append(("GET", url, kwargs))
        return self.get_response


def completed_order_body(value="25.00", currency="GBP", capture_status="COMPLETED"):
    return {
        "id": PAYPAL_ORDER_ID,
        "status": "COMPLETED",
        "payment_source": {"paypal": {"email_address": "buyer@example.com"}},
        "purchase_units": [
            {
                "payments": {
                    "captures": [
                        {
                            "id": "3C679366HH908993F",
                            "status": capture_status,
                            "amount": {"currency_code": currency, "value": value},
                        }
                    ]
                }
            }
        ],
    }


@pytest.fixture
def paypal(settings):
    settings.PAYPAL_CLIENT_ID = "client-id"
    settings.PAYPAL_CLIENT_SECRET = "client-secret"
    settings.PAYPAL_WEBHOOK_ID = "WH-TEST"
    settings.PAYPAL_MODE = "sandbox"
    settings.FRONTEND_URL = "https://jozabloom.test"
    cache.clear()
    fake = FakePayPal()
    with mock.patch("services.paypal.requests.post", side_effect=fake.post), mock.patch(
        "services.paypal.requests.get", side_effect=fake.get
    ), mock.patch("apps.shop.action._send_order_confirmation") as send_email:
        fake.send_email = send_email
        yield fake


@pytest.fixture
def product(db):
    category = Category.objects.create(name="Haircare", slug="haircare")
    return Product.objects.create(slug="growth-oil", name="Growth Oil", category=category, price=Decimal("12.50"))


@pytest.fixture
def client():
    return APIClient()


def place_order(client, product):
    response = client.post(
        f"{API}/orders/",
        {
            "customer_name": "Ada Buyer",
            "customer_email": "ada@example.com",
            "items": [{"slug": product.slug, "quantity": 2}],
        },
        format="json",
    )
    assert response.status_code == 201, response.data
    return response.data


@pytest.mark.django_db
def test_checkout_creates_paypal_order_and_returns_approve_url(client, product, paypal):
    data = place_order(client, product)

    assert data["payment"]["approve_url"].startswith("https://www.sandbox.paypal.com/checkoutnow")
    order = Order.objects.get(code=data["order"]["code"])
    assert order.status == OrderStatusEnum.PENDING
    assert order.paypal_order_id == PAYPAL_ORDER_ID

    create_call = next(c for c in paypal.calls if c[1].endswith("/v2/checkout/orders"))
    payload = create_call[2]["json"]
    unit = payload["purchase_units"][0]
    assert unit["amount"] == {"currency_code": "GBP", "value": "25.00"}
    assert unit["custom_id"] == order.code
    context = payload["payment_source"]["paypal"]["experience_context"]
    assert context["return_url"] == f"https://jozabloom.test/shop/payment-confirmation?order={order.code}"
    assert context["cancel_url"].endswith("&cancelled=1")
    assert create_call[2]["headers"]["Authorization"] == "Bearer test-token"


@pytest.mark.django_db
def test_checkout_marks_order_failed_when_paypal_is_down(client, product, paypal, settings):
    settings.PAYPAL_CLIENT_ID = ""
    response = client.post(
        f"{API}/orders/",
        {"customer_name": "A", "customer_email": "a@example.com", "items": [{"slug": product.slug, "quantity": 1}]},
        format="json",
    )
    assert response.status_code == 400
    assert Order.objects.get().status == OrderStatusEnum.FAILED


@pytest.mark.django_db
def test_confirm_captures_and_marks_paid(client, product, paypal):
    code = place_order(client, product)["order"]["code"]
    paypal.capture_response = FakeResponse(201, completed_order_body())

    response = client.post(
        f"{API}/orders/verify-payment/", {"order_code": code, "paypal_order_id": PAYPAL_ORDER_ID}, format="json"
    )

    assert response.status_code == 200
    assert response.data["status"] == "paid"
    order = Order.objects.get(code=code)
    assert order.paypal_capture_id == "3C679366HH908993F"
    assert order.payment_method == "paypal"
    paypal.send_email.assert_called_once()

    capture_call = next(c for c in paypal.calls if c[1].endswith("/capture"))
    assert capture_call[2]["headers"]["PayPal-Request-Id"] == f"capture-{PAYPAL_ORDER_ID}"


@pytest.mark.django_db
def test_confirm_twice_only_captures_once(client, product, paypal):
    code = place_order(client, product)["order"]["code"]
    paypal.capture_response = FakeResponse(201, completed_order_body())
    body = {"order_code": code, "paypal_order_id": PAYPAL_ORDER_ID}

    client.post(f"{API}/orders/verify-payment/", body, format="json")
    response = client.post(f"{API}/orders/verify-payment/", body, format="json")

    assert response.data["status"] == "paid"
    assert len([c for c in paypal.calls if c[1].endswith("/capture")]) == 1
    paypal.send_email.assert_called_once()


@pytest.mark.django_db
def test_confirm_rejects_mismatched_paypal_order(client, product, paypal):
    code = place_order(client, product)["order"]["code"]
    response = client.post(
        f"{API}/orders/verify-payment/", {"order_code": code, "paypal_order_id": "SOMEONE-ELSES"}, format="json"
    )
    assert response.status_code == 404
    assert not [c for c in paypal.calls if c[1].endswith("/capture")]


@pytest.mark.django_db
def test_amount_mismatch_is_not_marked_paid(client, product, paypal):
    code = place_order(client, product)["order"]["code"]
    paypal.capture_response = FakeResponse(201, completed_order_body(value="0.01"))

    response = client.post(
        f"{API}/orders/verify-payment/", {"order_code": code, "paypal_order_id": PAYPAL_ORDER_ID}, format="json"
    )

    assert response.data["status"] == "pending"
    assert Order.objects.get(code=code).paypal_capture_id == "3C679366HH908993F"
    paypal.send_email.assert_not_called()


@pytest.mark.django_db
def test_already_captured_falls_back_to_get_order(client, product, paypal):
    code = place_order(client, product)["order"]["code"]
    paypal.capture_response = FakeResponse(422, {"details": [{"issue": "ORDER_ALREADY_CAPTURED"}]})
    paypal.get_response = FakeResponse(200, completed_order_body())

    response = client.post(
        f"{API}/orders/verify-payment/", {"order_code": code, "paypal_order_id": PAYPAL_ORDER_ID}, format="json"
    )
    assert response.data["status"] == "paid"


@pytest.mark.django_db
def test_declined_funding_marks_failed(client, product, paypal):
    code = place_order(client, product)["order"]["code"]
    paypal.capture_response = FakeResponse(422, {"details": [{"issue": "INSTRUMENT_DECLINED"}]})

    response = client.post(
        f"{API}/orders/verify-payment/", {"order_code": code, "paypal_order_id": PAYPAL_ORDER_ID}, format="json"
    )
    assert response.data["status"] == "failed"


@pytest.mark.django_db
def test_pending_capture_stays_pending(client, product, paypal):
    code = place_order(client, product)["order"]["code"]
    paypal.capture_response = FakeResponse(201, completed_order_body(capture_status="PENDING"))

    response = client.post(
        f"{API}/orders/verify-payment/", {"order_code": code, "paypal_order_id": PAYPAL_ORDER_ID}, format="json"
    )
    assert response.data["status"] == "pending"


def webhook_headers():
    return {
        "HTTP_PAYPAL_AUTH_ALGO": "SHA256withRSA",
        "HTTP_PAYPAL_CERT_URL": "https://api.sandbox.paypal.com/v1/notifications/certs/CERT",
        "HTTP_PAYPAL_TRANSMISSION_ID": "tx-1",
        "HTTP_PAYPAL_TRANSMISSION_SIG": "sig",
        "HTTP_PAYPAL_TRANSMISSION_TIME": "2026-12-17T10:00:00Z",
    }


def post_webhook(client, event):
    return client.post(
        f"{API}/paypal-webhook/", data=json.dumps(event), content_type="application/json", **webhook_headers()
    )


@pytest.mark.django_db
def test_webhook_rejects_bad_signature(client, product, paypal):
    paypal.verify_status = "FAILURE"
    response = post_webhook(client, {"event_type": "PAYMENT.CAPTURE.COMPLETED", "resource": {}})
    assert response.status_code == 400


@pytest.mark.django_db
def test_webhook_rejects_missing_headers(client, paypal):
    response = client.post(f"{API}/paypal-webhook/", data="{}", content_type="application/json")
    assert response.status_code == 400


@pytest.mark.django_db
def test_webhook_signature_request_embeds_raw_body(client, product, paypal):
    event = {"id": "WH-1", "event_type": "SOMETHING.ELSE", "resource": {"amount": 1.10}}
    raw = json.dumps(event)
    client.post(f"{API}/paypal-webhook/", data=raw, content_type="application/json", **webhook_headers())

    verify_call = next(c for c in paypal.calls if c[1].endswith("/verify-webhook-signature"))
    sent = verify_call[2]["data"].decode("utf-8")
    assert sent.endswith(', "webhook_event": ' + raw + "}")
    parsed = json.loads(sent)
    assert parsed["webhook_id"] == "WH-TEST"
    assert parsed["transmission_id"] == "tx-1"


@pytest.mark.django_db
def test_webhook_capture_completed_marks_paid(client, product, paypal):
    code = place_order(client, product)["order"]["code"]
    response = post_webhook(
        client,
        {
            "id": "WH-2",
            "event_type": "PAYMENT.CAPTURE.COMPLETED",
            "resource": {
                "id": "CAPTURE-1",
                "status": "COMPLETED",
                "custom_id": code,
                "amount": {"currency_code": "GBP", "value": "25.00"},
                "supplementary_data": {"related_ids": {"order_id": PAYPAL_ORDER_ID}},
            },
        },
    )
    assert response.status_code == 200
    order = Order.objects.get(code=code)
    assert order.status == OrderStatusEnum.PAID
    assert order.paypal_capture_id == "CAPTURE-1"


@pytest.mark.django_db
def test_webhook_order_approved_captures_server_side(client, product, paypal):
    code = place_order(client, product)["order"]["code"]
    paypal.capture_response = FakeResponse(201, completed_order_body())

    response = post_webhook(
        client, {"id": "WH-3", "event_type": "CHECKOUT.ORDER.APPROVED", "resource": {"id": PAYPAL_ORDER_ID}}
    )
    assert response.status_code == 200
    assert Order.objects.get(code=code).status == OrderStatusEnum.PAID


@pytest.mark.django_db
def test_webhook_denied_does_not_undo_paid_order(client, product, paypal):
    code = place_order(client, product)["order"]["code"]
    Order.objects.filter(code=code).update(status=OrderStatusEnum.PAID)

    post_webhook(
        client,
        {
            "event_type": "PAYMENT.CAPTURE.DENIED",
            "resource": {"custom_id": code, "supplementary_data": {"related_ids": {"order_id": PAYPAL_ORDER_ID}}},
        },
    )
    assert Order.objects.get(code=code).status == OrderStatusEnum.PAID
