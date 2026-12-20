"""
PayPal Checkout (Orders v2 API) — JOZA Bloom marketplace payments, GBP.

Flow:
  1. create_order()  -> PayPal order id + the approval URL the browser is sent to.
  2. Customer approves on PayPal, PayPal redirects back to our return_url with ?token=<order id>.
  3. capture_order() -> actually takes the money. Nothing is charged until this succeeds.
  4. Webhooks (verify_webhook_signature) are the server-to-server backup for customers who
     approve but never make it back to the return_url.
"""
import json
import logging

import requests
from django.conf import settings
from django.core.cache import cache

from services.custom_errors import PaymentException

logger = logging.getLogger("default")

CURRENCY = "GBP"
_TOKEN_CACHE_KEY = "paypal_access_token"
_UNREACHABLE = "Could not reach the payment provider — please try again."


def _base_url():
    if settings.PAYPAL_MODE == "live":
        return "https://api-m.paypal.com"
    return "https://api-m.sandbox.paypal.com"


def _parse(response):
    try:
        return response.json()
    except ValueError:
        return {}


def _access_token():
    token = cache.get(_TOKEN_CACHE_KEY)
    if token:
        return token

    if not settings.PAYPAL_CLIENT_ID or not settings.PAYPAL_CLIENT_SECRET:
        logger.error("PayPal credentials are not configured")
        raise PaymentException("Payments are temporarily unavailable — please try again later.")

    try:
        response = requests.post(
            f"{_base_url()}/v1/oauth2/token",
            data={"grant_type": "client_credentials"},
            auth=(settings.PAYPAL_CLIENT_ID, settings.PAYPAL_CLIENT_SECRET),
            timeout=15,
        )
    except requests.RequestException as ex:
        logger.error(f"PayPal token request failed: {ex}")
        raise PaymentException(_UNREACHABLE)

    body = _parse(response)
    if response.status_code != 200 or "access_token" not in body:
        logger.error(f"PayPal token request rejected: {response.status_code} {body}")
        raise PaymentException("Payments are temporarily unavailable — please try again later.")

    token = body["access_token"]
    # Refresh a minute early so a token never expires mid-request.
    cache.set(_TOKEN_CACHE_KEY, token, max(int(body.get("expires_in", 300)) - 60, 60))
    return token


def _headers(request_id=None):
    headers = {
        "Authorization": f"Bearer {_access_token()}",
        "Content-Type": "application/json",
    }
    if request_id:
        # Makes the call idempotent on PayPal's side: a retry with the same id returns the
        # original result instead of performing the action twice.
        headers["PayPal-Request-Id"] = request_id
    return headers


def create_order(*, reference, amount, return_url, cancel_url, description="JOZA Bloom order"):
    """
    reference: our Order.code — stored on PayPal as custom_id/invoice_id so webhooks and the
    PayPal dashboard can be matched back to our order.
    amount: Decimal in pounds.
    Returns {"id": <paypal order id>, "approve_url": <url to send the browser to>}.
    """
    payload = {
        "intent": "CAPTURE",
        "purchase_units": [
            {
                "reference_id": reference,
                "custom_id": reference,
                "invoice_id": reference,
                "description": description[:127],
                "amount": {"currency_code": CURRENCY, "value": f"{amount:.2f}"},
            }
        ],
        "payment_source": {
            "paypal": {
                "experience_context": {
                    "brand_name": "JOZA Bloom",
                    "locale": "en-GB",
                    # Open on the debit/credit card form so customers can pay without a PayPal
                    # account; those who have one can still log in from the same page.
                    "landing_page": "GUEST_CHECKOUT",
                    # Shipping address is collected on our own checkout form.
                    "shipping_preference": "NO_SHIPPING",
                    "user_action": "PAY_NOW",
                    "return_url": return_url,
                    "cancel_url": cancel_url,
                }
            }
        },
    }
    try:
        response = requests.post(
            f"{_base_url()}/v2/checkout/orders",
            json=payload,
            headers=_headers(request_id=f"create-{reference}"),
            timeout=15,
        )
    except requests.RequestException as ex:
        logger.error(f"PayPal create order request failed: {ex}")
        raise PaymentException(_UNREACHABLE)

    body = _parse(response)
    if response.status_code not in (200, 201):
        logger.error(f"PayPal create order failed: {response.status_code} {body}")
        raise PaymentException("Could not start payment — please try again.")

    approve_url = next(
        (link["href"] for link in body.get("links", []) if link.get("rel") in ("payer-action", "approve")),
        None,
    )
    if not approve_url:
        logger.error(f"PayPal create order returned no approval link: {body}")
        raise PaymentException("Could not start payment — please try again.")

    return {"id": body["id"], "approve_url": approve_url}


def get_order(paypal_order_id):
    try:
        response = requests.get(
            f"{_base_url()}/v2/checkout/orders/{paypal_order_id}", headers=_headers(), timeout=15
        )
    except requests.RequestException as ex:
        logger.error(f"PayPal get order request failed: {ex}")
        raise PaymentException(_UNREACHABLE)

    body = _parse(response)
    if response.status_code != 200:
        logger.error(f"PayPal get order failed: {response.status_code} {body}")
        raise PaymentException("Could not verify payment.")
    return body


def capture_order(paypal_order_id):
    """
    Captures an approved order. Safe to call twice (redirect + webhook racing): if PayPal
    says it is already captured, the current order state is fetched and returned instead.
    Returns the PayPal order body.
    """
    try:
        response = requests.post(
            f"{_base_url()}/v2/checkout/orders/{paypal_order_id}/capture",
            headers=_headers(request_id=f"capture-{paypal_order_id}"),
            timeout=30,
        )
    except requests.RequestException as ex:
        logger.error(f"PayPal capture request failed: {ex}")
        raise PaymentException(_UNREACHABLE)

    body = _parse(response)
    if response.status_code in (200, 201):
        return body

    issues = {d.get("issue") for d in body.get("details", [])}
    if "ORDER_ALREADY_CAPTURED" in issues:
        return get_order(paypal_order_id)

    logger.error(f"PayPal capture failed for {paypal_order_id}: {response.status_code} {body}")
    if issues & {"INSTRUMENT_DECLINED", "PAYER_ACTION_REQUIRED", "ORDER_NOT_APPROVED"}:
        # Not a system failure — the customer has to approve or pick another funding source.
        return {"id": paypal_order_id, "status": "NOT_CAPTURED", "issues": sorted(issues)}
    raise PaymentException("Could not complete payment — please try again.")


def extract_capture(order_body):
    """Returns the first capture of a PayPal order body ({} if none)."""
    for unit in order_body.get("purchase_units", []):
        captures = (unit.get("payments") or {}).get("captures") or []
        if captures:
            return captures[0]
    return {}


def verify_webhook_signature(headers, raw_body):
    """
    Asks PayPal to verify a webhook's signature. raw_body (bytes) is embedded verbatim rather
    than re-serialized, because re-encoding the parsed JSON can change it and break the check.
    """
    if not settings.PAYPAL_WEBHOOK_ID:
        logger.error("PAYPAL_WEBHOOK_ID is not configured — rejecting webhook")
        return False

    fields = {
        "auth_algo": headers.get("PAYPAL-AUTH-ALGO", ""),
        "cert_url": headers.get("PAYPAL-CERT-URL", ""),
        "transmission_id": headers.get("PAYPAL-TRANSMISSION-ID", ""),
        "transmission_sig": headers.get("PAYPAL-TRANSMISSION-SIG", ""),
        "transmission_time": headers.get("PAYPAL-TRANSMISSION-TIME", ""),
        "webhook_id": settings.PAYPAL_WEBHOOK_ID,
    }
    if not all(fields.values()):
        return False

    payload = json.dumps(fields)[:-1] + ', "webhook_event": ' + raw_body.decode("utf-8") + "}"
    try:
        response = requests.post(
            f"{_base_url()}/v1/notifications/verify-webhook-signature",
            data=payload.encode("utf-8"),
            headers=_headers(),
            timeout=15,
        )
    except (requests.RequestException, PaymentException) as ex:
        logger.error(f"PayPal webhook verification request failed: {ex}")
        return False

    body = _parse(response)
    if response.status_code != 200 or body.get("verification_status") != "SUCCESS":
        logger.error(f"PayPal webhook verification failed: {response.status_code} {body}")
        return False
    return True
