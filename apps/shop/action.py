import logging
from datetime import date

from django.conf import settings
from django.db import transaction
from django.utils.text import slugify

from apps.shop.enums import OrderStatusEnum
from apps.shop.models import Order, OrderItem, Product
from services.custom_errors import ObjectNotFoundException, ValidationError
from services.utils.enums import EmailTemplateEnum

logger = logging.getLogger("default")


def generate_unique_product_slug(name):
    base = slugify(name)[:170] or "product"
    slug = base
    suffix = 1
    while Product.objects.filter(slug=slug).exists():
        suffix += 1
        slug = f"{base}-{suffix}"
    return slug


def create_product(data):
    return Product.objects.create(slug=generate_unique_product_slug(data["name"]), **data)


def update_product(product, data):
    if "name" in data and data["name"] != product.name:
        data = {**data, "slug": generate_unique_product_slug(data["name"])}
    for key, value in data.items():
        setattr(product, key, value)
    product.save()
    return product


def delete_product(product):
    product.delete()


@transaction.atomic
def create_order(customer_data, cart_items, user=None):
    """
    cart_items: [{"product": Product instance, "quantity": int}, ...]
    """
    if not cart_items:
        raise ValidationError("Your cart is empty")

    subtotal = sum(item["product"].price * item["quantity"] for item in cart_items)

    order = Order.objects.create(
        user=user,
        customer_name=customer_data.get("customer_name"),
        customer_email=customer_data.get("customer_email"),
        customer_phone=customer_data.get("customer_phone", ""),
        shipping_address=customer_data.get("shipping_address", ""),
        subtotal=subtotal,
        total=subtotal,
    )

    OrderItem.objects.bulk_create(
        [
            OrderItem(
                order=order,
                product=item["product"],
                quantity=item["quantity"],
                unit_price=item["product"].price,
            )
            for item in cart_items
        ]
    )
    # No confirmation email here — the order is still unpaid. One goes out once
    # the PayPal capture actually succeeds (see _mark_paid).
    return order


def _send_order_confirmation(order):
    from apps.user.tasks import send_email_task

    try:
        send_email_task.delay(
            to=order.customer_email,
            subject="Your JOZA Bloom order confirmation",
            template=EmailTemplateEnum.ORDER_CONFIRMATION,
            context={
                "name": order.customer_name,
                "order_code": order.code,
                "total": f"{order.total:.2f}",
                "year": date.today().year,
                "title": "Order received",
            },
            reply_to=settings.EMAIL_HOST_USER,
        )
    except Exception as ex:
        logger.error(f"Could not send order confirmation email: {ex}")


def mark_order_status(order, status):
    order.status = status
    order.save(update_fields=["status", "updated_at"])
    return order


def start_order_payment(order, *, return_url, cancel_url):
    """
    Creates the PayPal order for one of our (pending) orders and remembers its id.
    Returns {"paypal_order_id", "approve_url"} — the browser is sent to approve_url next.
    """
    from services import paypal

    result = paypal.create_order(
        reference=order.code,
        amount=order.total,
        return_url=return_url,
        cancel_url=cancel_url,
        description=f"JOZA Bloom order {order.code}",
    )
    order.paypal_order_id = result["id"]
    order.save(update_fields=["paypal_order_id", "updated_at"])
    return {"paypal_order_id": result["id"], "approve_url": result["approve_url"]}


def _amount_matches(order, amount):
    amount = amount or {}
    return amount.get("currency_code") == "GBP" and amount.get("value") == f"{order.total:.2f}"


def _mark_paid(order, *, capture_id, payment_method):
    order.status = OrderStatusEnum.PAID
    order.paypal_capture_id = capture_id or ""
    order.payment_method = payment_method or "paypal"
    order.save(update_fields=["status", "paypal_capture_id", "payment_method", "updated_at"])
    _send_order_confirmation(order)


def _mark_failed(order):
    order.status = OrderStatusEnum.FAILED
    order.save(update_fields=["status", "updated_at"])


def _apply_capture_result(order, paypal_order):
    """
    Applies a PayPal order body (from capture or get) to our order. Idempotent: a paid order
    is never touched again, so the redirect-back call and the webhooks can safely race.
    """
    from services.paypal import extract_capture

    if order.status == OrderStatusEnum.PAID:
        return order

    if paypal_order.get("status") == "NOT_CAPTURED":
        # Funding source declined / payer action needed — no money was taken.
        _mark_failed(order)
        return order

    capture = extract_capture(paypal_order)
    capture_status = capture.get("status")
    payment_method = next(iter(paypal_order.get("payment_source") or {}), "paypal")

    if capture_status == "COMPLETED":
        if not _amount_matches(order, capture.get("amount")):
            # Money was taken but not the amount we expected — never auto-mark this as paid.
            logger.error(
                f"PayPal amount mismatch on {order.code}: expected GBP {order.total:.2f}, "
                f"got {capture.get('amount')} (capture {capture.get('id')}) — needs manual review"
            )
            order.paypal_capture_id = capture.get("id") or ""
            order.save(update_fields=["paypal_capture_id", "updated_at"])
            return order
        _mark_paid(order, capture_id=capture.get("id"), payment_method=payment_method)
    elif capture_status == "PENDING":
        # PayPal is holding the funds (e.g. under review). Stays pending; the
        # PAYMENT.CAPTURE.COMPLETED webhook finishes it later.
        order.paypal_capture_id = capture.get("id") or ""
        order.save(update_fields=["paypal_capture_id", "updated_at"])
    elif capture_status in ("DECLINED", "FAILED"):
        _mark_failed(order)
    return order


@transaction.atomic
def confirm_order_payment(order_code, paypal_order_id):
    """
    Called by the customer-facing endpoint after PayPal redirects the browser back. The
    PayPal order id from the URL must match the one stored when checkout started, so a
    customer can't confirm one order with another order's payment.
    """
    from services.paypal import capture_order

    order = Order.objects.select_for_update().filter(code=order_code).first()
    if not order or not order.paypal_order_id or order.paypal_order_id != paypal_order_id:
        raise ObjectNotFoundException("Order not found")

    if order.status == OrderStatusEnum.PAID:
        return order

    return _apply_capture_result(order, capture_order(paypal_order_id))


@transaction.atomic
def handle_paypal_order_approved(paypal_order_id):
    """
    CHECKOUT.ORDER.APPROVED webhook: the customer approved but may never have come back to
    our site (closed tab, network drop) — capture server-side so the order still completes.
    """
    from services.paypal import capture_order

    order = Order.objects.select_for_update().filter(paypal_order_id=paypal_order_id).first()
    if not order or order.status != OrderStatusEnum.PENDING:
        return order
    return _apply_capture_result(order, capture_order(paypal_order_id))


@transaction.atomic
def handle_paypal_capture_event(event_type, capture):
    """
    PAYMENT.CAPTURE.COMPLETED / DENIED / DECLINED webhooks. `capture` is the webhook resource.
    """
    paypal_order_id = ((capture.get("supplementary_data") or {}).get("related_ids") or {}).get("order_id")
    order = None
    if paypal_order_id:
        order = Order.objects.select_for_update().filter(paypal_order_id=paypal_order_id).first()
    if not order and capture.get("custom_id"):
        order = Order.objects.select_for_update().filter(code=capture["custom_id"]).first()
    if not order or order.status == OrderStatusEnum.PAID:
        return order

    if event_type == "PAYMENT.CAPTURE.COMPLETED":
        if not _amount_matches(order, capture.get("amount")):
            logger.error(
                f"PayPal webhook amount mismatch on {order.code}: expected GBP {order.total:.2f}, "
                f"got {capture.get('amount')} (capture {capture.get('id')}) — needs manual review"
            )
            return order
        _mark_paid(order, capture_id=capture.get("id"), payment_method=order.payment_method or "paypal")
    elif event_type in ("PAYMENT.CAPTURE.DENIED", "PAYMENT.CAPTURE.DECLINED"):
        _mark_failed(order)
    return order
