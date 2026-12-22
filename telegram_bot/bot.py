import io
import logging
import os
from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)
from api_client import DjangoAPIClient

load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
ADMIN_IDS = {
    int(item.strip())
    for item in os.getenv("TELEGRAM_ADMIN_IDS", "").split(",")
    if item.strip().lstrip("-").isdigit()
}

api = DjangoAPIClient()

(
    ADD_NAME,
    ADD_CATEGORY,
    ADD_PRICE,
    ADD_SIZE,
    ADD_COLOR,
    ADD_CONDITION,
    ADD_MEASUREMENTS,
    ADD_DESCRIPTION,
    ADD_PHOTO,
) = range(9)


def _is_authorized(update: Update) -> bool:
    user = update.effective_user
    return bool(user and user.id in ADMIN_IDS)


async def _reject_unauthorized(update: Update) -> None:
    if update.message:
        await update.message.reply_text("Unauthorized. This administration bot is restricted to AASTU Thrifts owners.")
    elif update.callback_query:
        await update.callback_query.answer("Unauthorized.", show_alert=True)


def _main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Pending Orders", callback_data="menu:pending"),
                InlineKeyboardButton("Recent Orders", callback_data="menu:orders"),
            ],
            [
                InlineKeyboardButton("Payment Submissions", callback_data="menu:payments"),
                InlineKeyboardButton("Available Products", callback_data="menu:products"),
            ],
            [
                InlineKeyboardButton("Sales Report", callback_data="sales_period:daily"),
                InlineKeyboardButton("Help", callback_data="menu:help"),
            ],
        ]
    )


def _format_order_text(order: dict) -> str:
    items = "\n".join(
        f"- {item['product_name_snapshot']} x{item['quantity']} (ETB {item['unit_price']})"
        for item in order.get("items", [])
    )
    payment = order.get("payment_info") or {}
    payment_status = payment.get("payment_status_display", "Not submitted")
    return (
        f"Order {order['order_number']}\n"
        f"Status: {order['order_status_display']}\n"
        f"Customer: {order['customer_name']} ({order['customer_phone']})\n"
        f"Fulfillment: {order['fulfillment_method_display']}\n"
        f"Campus Location: {order['campus_location']}\n"
        f"Payment Method: {order['payment_method_display']}\n"
        f"Payment Status: {payment_status}\n\n"
        f"Items:\n{items}\n\n"
        f"Product Subtotal: ETB {order['subtotal']}\n"
        f"Total Amount Due: ETB {order['total_amount']}"
    )


def _order_actions_keyboard(order: dict) -> InlineKeyboardMarkup:
    oid = order["id"]
    rows = [
        [
            InlineKeyboardButton("View Payment", callback_data=f"payment_by_order:{oid}"),
            InlineKeyboardButton("Update Status", callback_data=f"order_status_menu:{oid}"),
        ]
    ]
    payment = order.get("payment_info")
    if payment and payment.get("payment_status") == "verification_pending":
        pid = payment["id"]
        rows.append(
            [
                InlineKeyboardButton("Approve Payment", callback_data=f"payment_approve:{pid}"),
                InlineKeyboardButton("Reject Payment", callback_data=f"payment_reject:{pid}"),
            ]
        )
    return InlineKeyboardMarkup(rows)


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return
    await update.message.reply_text(
        "AASTU Thrifts Store Administration\nSelect an action below or use /help to see commands.",
        reply_markup=_main_menu_keyboard(),
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return
    text = (
        "AASTU Thrifts Admin Commands:\n"
        "/start - Open management menu\n"
        "/orders - View recent orders\n"
        "/pending - View pending orders\n"
        "/payments - View payment submissions\n"
        "/products - View available products\n"
        "/addproduct - Start product creation\n"
        "/sales - Display sales statistics\n"
        "/help - Show commands"
    )
    await update.message.reply_text(text)


async def _send_orders_list(target, admin_id: int, pending_only: bool = False) -> None:
    params = {"page_size": 10}
    if pending_only:
        params["order_status"] = "payment_submitted"
    data = api.get("/admin/orders/", admin_id, params=params)
    orders = data.get("results", [])
    if pending_only:
        pending_unpaid = api.get("/admin/orders/", admin_id, params={"order_status": "pending_payment", "page_size": 5}).get("results", [])
        orders = orders + pending_unpaid

    if not orders:
        await target.reply_text("No matching orders found.")
        return

    for order in orders[:8]:
        await target.reply_text(_format_order_text(order), reply_markup=_order_actions_keyboard(order))


async def cmd_orders(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return
    await _send_orders_list(update.message, update.effective_user.id, pending_only=False)


async def cmd_pending(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return
    await _send_orders_list(update.message, update.effective_user.id, pending_only=True)


async def _send_payments_list(target, admin_id: int) -> None:
    data = api.get("/admin/payments/", admin_id, params={"payment_status": "verification_pending", "page_size": 10})
    payments = data.get("results", [])
    if not payments:
        await target.reply_text("No pending payment submissions awaiting verification.")
        return

    for p in payments[:8]:
        text = (
            f"Payment #{p['id']} for {p['order_number']}\n"
            f"Customer: {p['customer_name']} ({p['customer_phone']})\n"
            f"Method: {p['payment_method_display']}\n"
            f"Amount: ETB {p['amount']}\n"
            f"Ref: {p['transaction_reference'] or 'Not provided'}\n"
            f"Status: {p['payment_status_display']}"
        )
        kb = InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("View Receipt", callback_data=f"payment_receipt:{p['id']}")],
                [
                    InlineKeyboardButton("Approve Payment", callback_data=f"payment_approve:{p['id']}"),
                    InlineKeyboardButton("Reject Payment", callback_data=f"payment_reject:{p['id']}"),
                ],
            ]
        )
        await target.reply_text(text, reply_markup=kb)


async def cmd_payments(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return
    await _send_payments_list(update.message, update.effective_user.id)


async def _send_products_list(target, admin_id: int) -> None:
    data = api.get("/admin/products/", admin_id, params={"availability": "available", "page_size": 10})
    products = data.get("results", [])
    if not products:
        await target.reply_text("No available products in inventory.")
        return

    for p in products[:10]:
        text = (
            f"{p['name']}\n"
            f"Price: ETB {p['price']} | Size: {p['size']} | Condition: {p['condition_display']}\n"
            f"Status: {p['availability_display']} (Stock: {p['stock_quantity']})"
        )
        kb = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton("Mark Sold", callback_data=f"product_toggle_status:{p['id']}:sold"),
                    InlineKeyboardButton("Mark Available", callback_data=f"product_toggle_status:{p['id']}:available"),
                ]
            ]
        )
        await target.reply_text(text, reply_markup=kb)


async def cmd_products(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return
    await _send_products_list(update.message, update.effective_user.id)


async def _send_sales_report(target, admin_id: int, period: str = "daily") -> None:
    report = api.get("/admin/sales/", admin_id, params={"period": period})
    top_lines = "\n".join(
        f"- {item['name']}: {item['units_sold']} sold (ETB {item['revenue']})"
        for item in report.get("best_selling_products", [])
    ) or "No verified sales in this period."
    text = (
        f"Sales Report ({report['period'].capitalize()})\n"
        f"Confirmed Revenue: ETB {report['confirmed_revenue']}\n"
        f"Verified Paid Orders: {report['verified_orders_count']}\n"
        f"Completed Orders: {report['completed_orders_count']}\n"
        f"Pending Orders: {report['pending_orders_count']}\n\n"
        f"Best-Selling Products:\n{top_lines}"
    )
    kb = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Daily", callback_data="sales_period:daily"),
                InlineKeyboardButton("Weekly", callback_data="sales_period:weekly"),
                InlineKeyboardButton("Monthly", callback_data="sales_period:monthly"),
                InlineKeyboardButton("All Time", callback_data="sales_period:all"),
            ]
        ]
    )
    await target.reply_text(text, reply_markup=kb)


async def cmd_sales(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return
    await _send_sales_report(update.message, update.effective_user.id, period="daily")


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return

    query = update.callback_query
    await query.answer()
    admin_id = update.effective_user.id
    data = query.data or ""

    try:
        if data == "menu:pending":
            await _send_orders_list(query.message, admin_id, pending_only=True)
        elif data == "menu:orders":
            await _send_orders_list(query.message, admin_id, pending_only=False)
        elif data == "menu:payments":
            await _send_payments_list(query.message, admin_id)
        elif data == "menu:products":
            await _send_products_list(query.message, admin_id)
        elif data == "menu:help":
            await query.message.reply_text(
                "Commands: /start, /orders, /pending, /payments, /products, /addproduct, /sales, /help"
            )
        elif data.startswith("sales_period:"):
            period = data.split(":", 1)[1]
            await _send_sales_report(query.message, admin_id, period=period)
        elif data.startswith("order_view:"):
            order_id = data.split(":", 1)[1]
            order = api.get(f"/admin/orders/{order_id}/", admin_id)
            await query.message.reply_text(_format_order_text(order), reply_markup=_order_actions_keyboard(order))
        elif data.startswith("payment_by_order:"):
            order_id = data.split(":", 1)[1]
            order = api.get(f"/admin/orders/{order_id}/", admin_id)
            payment = order.get("payment_info")
            if not payment:
                await query.message.reply_text(f"No payment submission yet for {order['order_number']}.")
                return
            pid = payment["id"]
            kb = InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton("View Receipt", callback_data=f"payment_receipt:{pid}")],
                    [
                        InlineKeyboardButton("Approve Payment", callback_data=f"payment_approve:{pid}"),
                        InlineKeyboardButton("Reject Payment", callback_data=f"payment_reject:{pid}"),
                    ],
                ]
            )
            await query.message.reply_text(
                f"Payment #{pid} for {order['order_number']}\n"
                f"Status: {payment['payment_status_display']}\n"
                f"Amount: ETB {payment['amount']}\n"
                f"Ref: {payment['transaction_reference'] or 'Not provided'}",
                reply_markup=kb,
            )
        elif data.startswith("payment_receipt:"):
            payment_id = data.split(":", 1)[1]
            img_bytes = api.get_bytes(f"/payments/{payment_id}/receipt/", admin_id)
            await query.message.reply_photo(
                photo=io.BytesIO(img_bytes),
                caption=f"Payment receipt for Payment #{payment_id}",
            )
        elif data.startswith("payment_approve:"):
            payment_id = data.split(":", 1)[1]
            result = api.post(f"/admin/payments/{payment_id}/verify/", admin_id)
            await query.message.reply_text(
                f"Payment #{payment_id} for {result['order_number']} approved. Order status updated to Confirmed."
            )
        elif data.startswith("payment_reject:"):
            payment_id = data.split(":", 1)[1]
            result = api.post(
                f"/admin/payments/{payment_id}/reject/",
                admin_id,
                json={"reason": "Transaction could not be verified in store account."},
            )
            await query.message.reply_text(
                f"Payment #{payment_id} for {result['order_number']} rejected."
            )
        elif data.startswith("payment_confirm_order:") or data.startswith("payment_reject_order:"):
            action, order_id = data.split(":", 1)
            order = api.get(f"/admin/orders/{order_id}/", admin_id)
            payment = order.get("payment_info")
            if not payment:
                await query.message.reply_text(f"No payment proof submitted yet for {order['order_number']}.")
                return
            pid = payment["id"]
            if action == "payment_confirm_order":
                api.post(f"/admin/payments/{pid}/verify/", admin_id)
                await query.message.reply_text(f"Payment verified for {order['order_number']}.")
            else:
                api.post(f"/admin/payments/{pid}/reject/", admin_id, json={"reason": "Rejected by admin."})
                await query.message.reply_text(f"Payment rejected for {order['order_number']}.")
        elif data.startswith("order_status_menu:"):
            order_id = data.split(":", 1)[1]
            statuses = [
                ("Preparing", "preparing"),
                ("Ready for Pickup", "ready_for_pickup"),
                ("Out for Delivery", "out_for_delivery"),
                ("Completed", "completed"),
                ("Cancelled", "cancelled"),
            ]
            kb = InlineKeyboardMarkup(
                [[InlineKeyboardButton(label, callback_data=f"order_set_status:{order_id}:{code}")] for label, code in statuses]
            )
            await query.message.reply_text("Select new order status:", reply_markup=kb)
        elif data.startswith("order_set_status:"):
            _, order_id, new_status = data.split(":", 2)
            updated = api.patch(f"/admin/orders/{order_id}/status/", admin_id, json={"order_status": new_status})
            await query.message.reply_text(
                f"Order {updated['order_number']} status updated to {updated['order_status_display']}."
            )
        elif data.startswith("product_toggle_status:"):
            _, product_id, status_val = data.split(":", 2)
            payload = {"availability_status": status_val, "stock_quantity": 0 if status_val == "sold" else 1}
            updated = api.patch(f"/admin/products/{product_id}/", admin_id, json=payload)
            await query.message.reply_text(
                f"{updated['name']} marked as {updated['availability_display']}."
            )
    except Exception as exc:
        logger.exception("Callback error: %s", exc)
        await query.message.reply_text(f"Action failed: {exc}")


# /addproduct ConversationHandler
async def add_product_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return ConversationHandler.END
    context.user_data["new_product"] = {}
    await update.message.reply_text("Enter the product name (or /cancel to abort):")
    return ADD_NAME


async def add_product_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_product"]["name"] = update.message.text.strip()
    await update.message.reply_text("Enter the category name (e.g. Outerwear, Shirts & Tops, Trousers & Denim):")
    return ADD_CATEGORY


async def add_product_category(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_product"]["category_name"] = update.message.text.strip()
    await update.message.reply_text("Enter price in ETB (numbers only, e.g. 950):")
    return ADD_PRICE


async def add_product_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_product"]["price"] = update.message.text.strip()
    await update.message.reply_text("Enter size (e.g. M, L, XL, 32):")
    return ADD_SIZE


async def add_product_size(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_product"]["size"] = update.message.text.strip()
    await update.message.reply_text("Enter color (e.g. Deep Navy, Washed Indigo):")
    return ADD_COLOR


async def add_product_color(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_product"]["color"] = update.message.text.strip()
    await update.message.reply_text("Enter condition (like_new, excellent, good, vintage_wear):")
    return ADD_CONDITION


async def add_product_condition(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    val = update.message.text.strip().lower()
    if val not in ("like_new", "excellent", "good", "vintage_wear"):
        val = "excellent"
    context.user_data["new_product"]["condition"] = val
    await update.message.reply_text("Enter measurements (e.g. Chest 56cm, Length 68cm):")
    return ADD_MEASUREMENTS


async def add_product_measurements(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_product"]["measurements"] = update.message.text.strip()
    await update.message.reply_text("Enter product description:")
    return ADD_DESCRIPTION


async def add_product_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_product"]["description"] = update.message.text.strip()
    await update.message.reply_text("Send a product photo now, or type /skip to create without a photo:")
    return ADD_PHOTO


async def _finalize_product_creation(update: Update, context: ContextTypes.DEFAULT_TYPE, photo_bytes: bytes | None) -> int:
    admin_id = update.effective_user.id
    payload = context.user_data.get("new_product", {})
    payload["stock_quantity"] = 1
    payload["availability_status"] = "available"
    try:
        created = api.post("/admin/products/", admin_id, json=payload)
        if photo_bytes:
            api.upload_product_image(created["id"], admin_id, photo_bytes)
        await update.message.reply_text(
            f"Product created: {created['name']} (ETB {created['price']}, Size {created['size']})."
        )
    except Exception as exc:
        await update.message.reply_text(f"Failed to create product: {exc}")
    context.user_data.pop("new_product", None)
    return ConversationHandler.END


async def add_product_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    photo = update.message.photo[-1]
    tg_file = await photo.get_file()
    buf = io.BytesIO()
    await tg_file.download_to_memory(buf)
    return await _finalize_product_creation(update, context, buf.getvalue())


async def add_product_skip_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    return await _finalize_product_creation(update, context, None)


async def add_product_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.pop("new_product", None)
    await update.message.reply_text("Product creation cancelled.")
    return ConversationHandler.END


def build_application() -> Application:
    if not BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set.")

    app = Application.builder().token(BOT_TOKEN).build()

    add_product_conv = ConversationHandler(
        entry_points=[CommandHandler("addproduct", add_product_start)],
        states={
            ADD_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_name)],
            ADD_CATEGORY: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_category)],
            ADD_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_price)],
            ADD_SIZE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_size)],
            ADD_COLOR: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_color)],
            ADD_CONDITION: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_condition)],
            ADD_MEASUREMENTS: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_measurements)],
            ADD_DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_description)],
            ADD_PHOTO: [
                MessageHandler(filters.PHOTO, add_product_photo),
                CommandHandler("skip", add_product_skip_photo),
            ],
        },
        fallbacks=[CommandHandler("cancel", add_product_cancel)],
    )

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("orders", cmd_orders))
    app.add_handler(CommandHandler("pending", cmd_pending))
    app.add_handler(CommandHandler("payments", cmd_payments))
    app.add_handler(CommandHandler("products", cmd_products))
    app.add_handler(CommandHandler("sales", cmd_sales))
    app.add_handler(add_product_conv)
    app.add_handler(CallbackQueryHandler(handle_callback))
    return app


if __name__ == "__main__":
    application = build_application()
    application.run_polling(allowed_updates=Update.ALL_TYPES)
