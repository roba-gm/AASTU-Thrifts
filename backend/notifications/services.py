import logging
import requests
from django.conf import settings
from store_settings.models import StoreSettings

logger = logging.getLogger(__name__)


def _get_target_chat_ids() -> list[str]:
    chat_ids: list[str] = []
    store = StoreSettings.get_solo()
    if store.telegram_chat_id and store.telegram_chat_id.strip():
        chat_ids.append(store.telegram_chat_id.strip())
    for admin_id in getattr(settings, "TELEGRAM_ADMIN_IDS", []):
        sid = str(admin_id)
        if sid not in chat_ids:
            chat_ids.append(sid)
    return chat_ids


def _send_telegram_message(text: str, reply_markup: dict | None = None) -> bool:
    if not getattr(settings, "TELEGRAM_NOTIFICATIONS_ENABLED", False):
        return False
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", "")
    if not token:
        logger.warning("TELEGRAM_NOTIFICATIONS_ENABLED is True but TELEGRAM_BOT_TOKEN is empty.")
        return False

    targets = _get_target_chat_ids()
    if not targets:
        logger.warning("No Telegram admin chat IDs configured for notifications.")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    sent_any = False
    for chat_id in targets:
        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup
        try:
            resp = requests.post(url, json=payload, timeout=8)
            if resp.ok:
                sent_any = True
            else:
                logger.error("Telegram sendMessage failed (%s): %s", resp.status_code, resp.text)
        except Exception as exc:
            logger.exception("Failed sending Telegram notification: %s", exc)
    return sent_any


def notify_new_order(order) -> bool:
    items_lines = "\n".join(
        f"- {item.product_name_snapshot} x{item.quantity} (ETB {item.unit_price})"
        for item in order.items.all()
    )
    text = (
        f"<b>New Order Received</b>\n"
        f"Order: <code>{order.order_number}</code>\n"
        f"Customer: {order.customer_name} ({order.customer_phone})\n"
        f"Fulfillment: {order.get_fulfillment_method_display()}\n"
        f"Campus Location: {order.campus_location}\n"
        f"Payment Method: {order.get_payment_method_display()}\n"
        f"Status: {order.get_order_status_display()}\n\n"
        f"<b>Items:</b>\n{items_lines}\n\n"
        f"Product Subtotal: ETB {order.subtotal}\n"
        f"Total Amount Due: <b>ETB {order.total_amount}</b>"
    )
    reply_markup = {
        "inline_keyboard": [
            [
                {"text": "View Order", "callback_data": f"order_view:{order.id}"},
                {"text": "View Payment", "callback_data": f"payment_by_order:{order.id}"},
            ],
            [
                {"text": "Confirm Payment", "callback_data": f"payment_confirm_order:{order.id}"},
                {"text": "Reject Payment", "callback_data": f"payment_reject_order:{order.id}"},
            ],
            [
                {"text": "Update Order Status", "callback_data": f"order_status_menu:{order.id}"},
            ],
        ]
    }
    return _send_telegram_message(text, reply_markup=reply_markup)


def notify_payment_submitted(payment) -> bool:
    order = payment.order
    ref = payment.transaction_reference or "Not provided"
    text = (
        f"<b>Payment Proof Submitted</b>\n"
        f"Order: <code>{order.order_number}</code>\n"
        f"Customer: {order.customer_name} ({order.customer_phone})\n"
        f"Method: {payment.get_payment_method_display()}\n"
        f"Transaction Ref: <code>{ref}</code>\n"
        f"Product Subtotal: ETB {order.subtotal}\n"
        f"Submitted Amount: <b>ETB {payment.amount}</b>\n"
        f"Final Total Due: <b>ETB {order.total_amount}</b>\n\n"
        f"Verify the actual transaction in your bank or Telebirr account before approving."
    )
    reply_markup = {
        "inline_keyboard": [
            [
                {"text": "View Receipt", "callback_data": f"payment_receipt:{payment.id}"},
                {"text": "View Order", "callback_data": f"order_view:{order.id}"},
            ],
            [
                {"text": "Approve Payment", "callback_data": f"payment_approve:{payment.id}"},
                {"text": "Reject Payment", "callback_data": f"payment_reject:{payment.id}"},
            ],
        ]
    }
    return _send_telegram_message(text, reply_markup=reply_markup)
