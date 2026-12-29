import asyncio
import io
import logging
import os
import threading
from decimal import Decimal, InvalidOperation
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from dotenv import load_dotenv
from telegram import (
    BotCommand,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonCommands,
    ReplyKeyboardMarkup,
    Update,
)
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

MENU_BTN_PRODUCTS = "Manage Products"
MENU_BTN_ADD = "Add Product"
MENU_BTN_PENDING = "Pending Orders"
MENU_BTN_ORDERS = "Recent Orders"
MENU_BTN_PAYMENTS = "Payments"
MENU_BTN_SALES = "Sales Report"
MENU_BTN_MENU = "Main Menu"
MENU_BTN_HELP = "Help"

BOT_COMMANDS = [
    BotCommand("start", "Open admin menu and keyboard buttons"),
    BotCommand("menu", "Show inline quick actions"),
    BotCommand("products", "View, edit, or delete items"),
    BotCommand("addproduct", "Add a new item"),
    BotCommand("pending", "View pending orders"),
    BotCommand("orders", "View recent orders"),
    BotCommand("payments", "Verify payment submissions"),
    BotCommand("sales", "View sales statistics"),
    BotCommand("help", "Show admin commands"),
]


async def _api_call(func, *args, **kwargs):
    return await asyncio.to_thread(func, *args, **kwargs)

(
    ADD_CATEGORY,
    ADD_BRAND,
    ADD_SIZE,
    ADD_COLOR,
    ADD_PRICE,
    ADD_DESCRIPTION,
    ADD_PHOTO,
) = range(7)

(
    EDIT_MENU,
    EDIT_TEXT_VALUE,
    EDIT_CATEGORY,
    EDIT_CONDITION,
    EDIT_STATUS,
    EDIT_PHOTO,
) = range(10, 16)

CONDITION_OPTIONS = [
    ("Like New", "like_new"),
    ("Excellent", "excellent"),
    ("Good", "good"),
    ("Vintage Wear", "vintage_wear"),
]

STATUS_OPTIONS = [
    ("Available", "available"),
    ("Reserved", "reserved"),
    ("Sold", "sold"),
]

EDIT_FIELD_PROMPTS = {
    "name": "Enter the new product name:",
    "brand": "Enter the new brand (or /clear to empty):",
    "price": "Enter the new price in ETB (e.g. 950):",
    "size": "Enter the new size (or /clear to empty):",
    "color": "Enter the new color (or /clear to empty):",
    "description": "Enter the new description (or /clear to empty):",
    "stock": "Enter the new stock quantity (non-negative whole number, e.g. 1):",
}

# Category workflow definitions matching store item properties:
# - Hoodies: size, color, price, description
# - Trousers/Shorts: size, color, price, description
# - T-Shirts: size, color, price, description
# - Bags/Backpacks: color, size (optional), price, description
# - Shoes: brand(name), color, size, price (+ optional description)
# - Others: description, price
CATEGORY_CONFIG = {
    "hoodie": {
        "button": "Hoodie",
        "category_name": "Hoodies",
        "singular": "Hoodie",
        "steps": [ADD_SIZE, ADD_COLOR, ADD_PRICE, ADD_DESCRIPTION, ADD_PHOTO],
    },
    "trouser": {
        "button": "Trouser",
        "category_name": "Trousers & Shorts",
        "singular": "Trouser / Short",
        "steps": [ADD_SIZE, ADD_COLOR, ADD_PRICE, ADD_DESCRIPTION, ADD_PHOTO],
    },
    "tshirt": {
        "button": "T-Shirt",
        "category_name": "T-Shirts",
        "singular": "T-Shirt",
        "steps": [ADD_SIZE, ADD_COLOR, ADD_PRICE, ADD_DESCRIPTION, ADD_PHOTO],
    },
    "shoe": {
        "button": "Shoe",
        "category_name": "Shoes",
        "singular": "Shoe",
        "steps": [ADD_BRAND, ADD_COLOR, ADD_SIZE, ADD_PRICE, ADD_DESCRIPTION, ADD_PHOTO],
    },
    "bags": {
        "button": "Bags",
        "category_name": "Bags & Backpacks",
        "singular": "Bag / Backpack",
        "steps": [ADD_COLOR, ADD_SIZE, ADD_PRICE, ADD_DESCRIPTION, ADD_PHOTO],
    },
    "others": {
        "button": "Others",
        "category_name": "Others",
        "singular": "Item",
        "steps": [ADD_DESCRIPTION, ADD_PRICE, ADD_PHOTO],
    },
}


def _is_authorized(update: Update) -> bool:
    user = update.effective_user
    return bool(user and user.id in ADMIN_IDS)


async def _reject_unauthorized(update: Update) -> None:
    if update.message:
        await update.message.reply_text("Unauthorized. This administration bot is restricted to AASTU Thrifts owners.")
    elif update.callback_query:
        await update.callback_query.answer("Unauthorized.", show_alert=True)


def _reply_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [
            [MENU_BTN_PRODUCTS, MENU_BTN_ADD],
            [MENU_BTN_PENDING, MENU_BTN_ORDERS],
            [MENU_BTN_PAYMENTS, MENU_BTN_SALES],
            [MENU_BTN_MENU, MENU_BTN_HELP],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def _main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Pending Orders", callback_data="menu:pending"),
                InlineKeyboardButton("Recent Orders", callback_data="menu:orders"),
            ],
            [
                InlineKeyboardButton("Payment Submissions", callback_data="menu:payments"),
                InlineKeyboardButton("Manage Products", callback_data="menu:products"),
            ],
            [
                InlineKeyboardButton("Add Product", callback_data="menu:addproduct"),
                InlineKeyboardButton("Sales Report", callback_data="sales_period:daily"),
            ],
            [
                InlineKeyboardButton("Help", callback_data="menu:help"),
            ],
        ]
    )


def _category_selection_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Hoodie", callback_data="addcat:hoodie"),
                InlineKeyboardButton("Trouser", callback_data="addcat:trouser"),
                InlineKeyboardButton("T-Shirt", callback_data="addcat:tshirt"),
            ],
            [
                InlineKeyboardButton("Shoe", callback_data="addcat:shoe"),
                InlineKeyboardButton("Bags", callback_data="addcat:bags"),
                InlineKeyboardButton("Others", callback_data="addcat:others"),
            ],
            [
                InlineKeyboardButton("Cancel", callback_data="addcat:cancel"),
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
        "AASTU Thrifts Store Administration\nUse the menu buttons below anytime or /help for commands.",
        reply_markup=_reply_menu_keyboard(),
    )


async def cmd_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return
    await update.message.reply_text(
        "Select an action:",
        reply_markup=_main_menu_keyboard(),
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return
    text = (
        "AASTU Thrifts Admin Commands:\n"
        "/start - Open management menu & keyboard buttons\n"
        "/menu - Show inline quick actions\n"
        "/orders - View recent orders\n"
        "/pending - View pending orders\n"
        "/payments - View payment submissions\n"
        "/products - View, edit, or delete products\n"
        "/addproduct - Start product creation\n"
        "/editproduct <id> - Edit a product by ID\n"
        "/sales - Display sales statistics\n"
        "/help - Show commands"
    )
    await update.message.reply_text(text)


async def _send_orders_list(target, admin_id: int, pending_only: bool = False) -> None:
    if pending_only:
        submitted_data, unpaid_data = await asyncio.gather(
            _api_call(api.get, "/admin/orders/", admin_id, params={"order_status": "payment_submitted", "page_size": 8}),
            _api_call(api.get, "/admin/orders/", admin_id, params={"order_status": "pending_payment", "page_size": 5}),
        )
        orders = submitted_data.get("results", []) + unpaid_data.get("results", [])
    else:
        data = await _api_call(api.get, "/admin/orders/", admin_id, params={"page_size": 8})
        orders = data.get("results", [])

    if not orders:
        await target.reply_text("No matching orders found.")
        return

    for order in orders[:6]:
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
    data = await _api_call(
        api.get, "/admin/payments/", admin_id, params={"payment_status": "verification_pending", "page_size": 8}
    )
    payments = data.get("results", [])
    if not payments:
        await target.reply_text("No pending payment submissions awaiting verification.")
        return

    for p in payments[:6]:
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


def _format_product_text(p: dict, include_full_description: bool = False) -> str:
    parts = [f"Price: ETB {p['price']}"]
    if p.get("brand"):
        parts.append(f"Brand: {p['brand']}")
    if p.get("size"):
        parts.append(f"Size: {p['size']}")
    if p.get("color"):
        parts.append(f"Color: {p['color']}")
    category_name = (p.get("category") or {}).get("name", "")
    condition_display = p.get("condition_display") or p.get("condition") or ""
    availability_display = p.get("availability_display") or p.get("availability_status") or ""
    lines = [
        f"#{p['id']} - {p['name']}" + (f" [{category_name}]" if category_name else ""),
        " | ".join(parts),
        f"Condition: {condition_display} | Status: {availability_display} (Stock: {p['stock_quantity']})",
    ]
    desc = (p.get("description") or "").strip()
    if desc:
        if not include_full_description and len(desc) > 120:
            desc = desc[:117] + "..."
        lines.append(f"Description: {desc}")
    return "\n".join(lines)


def _product_actions_keyboard(p: dict) -> InlineKeyboardMarkup:
    pid = p["id"]
    status_val = p.get("availability_status")
    rows = [
        [
            InlineKeyboardButton("Edit", callback_data=f"product_edit_menu:{pid}"),
            InlineKeyboardButton("Delete", callback_data=f"product_delete_confirm:{pid}"),
        ]
    ]
    toggle_row = []
    if status_val != "sold":
        toggle_row.append(InlineKeyboardButton("Mark Sold", callback_data=f"product_toggle_status:{pid}:sold"))
    if status_val != "available":
        toggle_row.append(InlineKeyboardButton("Mark Available", callback_data=f"product_toggle_status:{pid}:available"))
    if toggle_row:
        rows.append(toggle_row)
    return InlineKeyboardMarkup(rows)


def _products_nav_keyboard(availability: str, page: int, has_prev: bool, has_next: bool) -> InlineKeyboardMarkup:
    filter_row = [
        InlineKeyboardButton(
            f"{'* ' if availability == 'all' else ''}All",
            callback_data="products_list:all:1",
        ),
        InlineKeyboardButton(
            f"{'* ' if availability == 'available' else ''}Available",
            callback_data="products_list:available:1",
        ),
        InlineKeyboardButton(
            f"{'* ' if availability == 'sold' else ''}Sold",
            callback_data="products_list:sold:1",
        ),
    ]
    rows = [filter_row]
    nav_row = []
    if has_prev:
        nav_row.append(InlineKeyboardButton("Previous", callback_data=f"products_list:{availability}:{page - 1}"))
    if has_next:
        nav_row.append(InlineKeyboardButton("Next", callback_data=f"products_list:{availability}:{page + 1}"))
    if nav_row:
        rows.append(nav_row)
    return InlineKeyboardMarkup(rows)


async def _send_products_list(
    target,
    admin_id: int,
    availability: str = "all",
    page: int = 1,
) -> None:
    params = {"page": page, "page_size": 5}
    if availability in ("available", "sold", "reserved"):
        params["availability"] = availability

    data = await _api_call(api.get, "/admin/products/", admin_id, params=params)
    products = data.get("results", [])
    has_prev = bool(data.get("previous"))
    has_next = bool(data.get("next"))
    nav_kb = _products_nav_keyboard(availability, page, has_prev, has_next)

    if not products:
        label = "products" if availability == "all" else f"{availability} products"
        await target.reply_text(f"No {label} found.", reply_markup=nav_kb)
        return

    for p in products:
        await target.reply_text(_format_product_text(p), reply_markup=_product_actions_keyboard(p))

    total = data.get("count", len(products))
    filter_label = availability.capitalize()
    await target.reply_text(
        f"Showing {filter_label} items (page {page}, {total} total). Use filters below or tap Edit/Delete on any item:",
        reply_markup=nav_kb,
    )


async def cmd_products(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return
    await _send_products_list(update.message, update.effective_user.id, availability="all", page=1)


async def _send_sales_report(target, admin_id: int, period: str = "daily") -> None:
    report = await _api_call(api.get, "/admin/sales/", admin_id, params={"period": period})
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
            await _send_products_list(query.message, admin_id, availability="all", page=1)
        elif data.startswith("products_list:"):
            _, availability, page_str = data.split(":", 2)
            page = int(page_str) if page_str.isdigit() and int(page_str) > 0 else 1
            await _send_products_list(query.message, admin_id, availability=availability, page=page)
        elif data == "menu:help":
            await query.message.reply_text(
                "Commands: /start, /orders, /pending, /payments, /products, /addproduct, /editproduct, /sales, /help"
            )
        elif data.startswith("sales_period:"):
            period = data.split(":", 1)[1]
            await _send_sales_report(query.message, admin_id, period=period)
        elif data.startswith("order_view:"):
            order_id = data.split(":", 1)[1]
            order = await _api_call(api.get, f"/admin/orders/{order_id}/", admin_id)
            await query.message.reply_text(_format_order_text(order), reply_markup=_order_actions_keyboard(order))
        elif data.startswith("payment_by_order:"):
            order_id = data.split(":", 1)[1]
            order = await _api_call(api.get, f"/admin/orders/{order_id}/", admin_id)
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
            img_bytes = await _api_call(api.get_bytes, f"/payments/{payment_id}/receipt/", admin_id)
            await query.message.reply_photo(
                photo=io.BytesIO(img_bytes),
                caption=f"Payment receipt for Payment #{payment_id}",
            )
        elif data.startswith("payment_approve:"):
            payment_id = data.split(":", 1)[1]
            result = await _api_call(api.post, f"/admin/payments/{payment_id}/verify/", admin_id)
            await query.message.reply_text(
                f"Payment #{payment_id} for {result['order_number']} approved. Order status updated to Confirmed."
            )
        elif data.startswith("payment_reject:"):
            payment_id = data.split(":", 1)[1]
            result = await _api_call(
                api.post,
                f"/admin/payments/{payment_id}/reject/",
                admin_id,
                json={"reason": "Transaction could not be verified in store account."},
            )
            await query.message.reply_text(
                f"Payment #{payment_id} for {result['order_number']} rejected."
            )
        elif data.startswith("payment_confirm_order:") or data.startswith("payment_reject_order:"):
            action, order_id = data.split(":", 1)
            order = await _api_call(api.get, f"/admin/orders/{order_id}/", admin_id)
            payment = order.get("payment_info")
            if not payment:
                await query.message.reply_text(f"No payment proof submitted yet for {order['order_number']}.")
                return
            pid = payment["id"]
            if action == "payment_confirm_order":
                await _api_call(api.post, f"/admin/payments/{pid}/verify/", admin_id)
                await query.message.reply_text(f"Payment verified for {order['order_number']}.")
            else:
                await _api_call(api.post, f"/admin/payments/{pid}/reject/", admin_id, json={"reason": "Rejected by admin."})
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
            updated = await _api_call(
                api.patch, f"/admin/orders/{order_id}/status/", admin_id, json={"order_status": new_status}
            )
            await query.message.reply_text(
                f"Order {updated['order_number']} status updated to {updated['order_status_display']}."
            )
        elif data.startswith("product_toggle_status:"):
            _, product_id, status_val = data.split(":", 2)
            payload = {"availability_status": status_val, "stock_quantity": 0 if status_val == "sold" else 1}
            updated = await _api_call(api.patch, f"/admin/products/{product_id}/", admin_id, json=payload)
            await query.edit_message_text(
                _format_product_text(updated),
                reply_markup=_product_actions_keyboard(updated),
            )
        elif data.startswith("product_delete_confirm:"):
            product_id = data.split(":", 1)[1]
            header_line = (getattr(query.message, "text", None) or "").splitlines()[0:1]
            label = header_line[0] if header_line else f"Item #{product_id}"
            kb = InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton("Yes, Delete", callback_data=f"product_delete_execute:{product_id}"),
                        InlineKeyboardButton("Cancel", callback_data=f"product_delete_cancel:{product_id}"),
                    ]
                ]
            )
            await query.edit_message_text(
                f"Are you sure you want to delete this item?\n\n{label}\n\nThis action cannot be undone.",
                reply_markup=kb,
            )
        elif data.startswith("product_delete_cancel:"):
            product_id = data.split(":", 1)[1]
            product = await _api_call(api.get, f"/admin/products/{product_id}/", admin_id)
            await query.edit_message_text(
                _format_product_text(product),
                reply_markup=_product_actions_keyboard(product),
            )
        elif data.startswith("product_delete_execute:"):
            product_id = data.split(":", 1)[1]
            try:
                await _api_call(api.delete, f"/admin/products/{product_id}/", admin_id)
                await query.edit_message_text(f"Deleted item #{product_id}.")
            except Exception as del_exc:
                try:
                    product = await _api_call(api.get, f"/admin/products/{product_id}/", admin_id)
                    await query.edit_message_text(
                        _format_product_text(product),
                        reply_markup=_product_actions_keyboard(product),
                    )
                except Exception:
                    pass
                await query.message.reply_text(f"Could not delete #{product_id}: {del_exc}")
    except Exception as exc:
        logger.exception("Callback error: %s", exc)
        await query.message.reply_text(f"Action failed: {exc}")


# /addproduct ConversationHandler with category buttons and per-category property prompts
def _prompt_for_state(state: int, cat_key: str) -> str:
    if state == ADD_BRAND:
        return "Enter shoe brand / name (e.g. Nike Air Force 1):"
    if state == ADD_SIZE:
        if cat_key == "shoe":
            return "Enter shoe size (e.g. 41, 42, 43):"
        if cat_key == "bags":
            return "Enter bag size or capacity (e.g. Medium, 20L, or /skip for One Size):"
        if cat_key == "trouser":
            return "Enter size (e.g. 30, 32, M, L):"
        return "Enter size (e.g. S, M, L, XL):"
    if state == ADD_COLOR:
        return "Enter color (e.g. Deep Navy, Black, White):"
    if state == ADD_PRICE:
        return "Enter price in ETB (numbers only, e.g. 950):"
    if state == ADD_DESCRIPTION:
        if cat_key == "shoe":
            return "Enter description (or /skip):"
        return "Enter item description:"
    if state == ADD_PHOTO:
        return "Send a product photo now, or type /skip to create without a photo:"
    return "Enter value:"


async def _advance_step(target, context: ContextTypes.DEFAULT_TYPE, current_state: int) -> int:
    cat_key = context.user_data.get("add_cat_key", "hoodie")
    steps = CATEGORY_CONFIG[cat_key]["steps"]
    idx = steps.index(current_state) if current_state in steps else -1
    next_state = steps[idx + 1] if idx + 1 < len(steps) else ADD_PHOTO
    await target.reply_text(_prompt_for_state(next_state, cat_key))
    return next_state


def _derive_product_name(payload: dict, cat_key: str) -> str:
    brand = (payload.get("brand") or "").strip()
    if brand:
        return brand[:200]
    desc = (payload.get("description") or "").strip()
    color = (payload.get("color") or "").strip()
    singular = CATEGORY_CONFIG[cat_key]["singular"]
    if cat_key == "others" and desc:
        first_line = desc.splitlines()[0].strip()
        return (first_line[:57] + "...") if len(first_line) > 60 else first_line
    if color:
        return f"{color} {singular}"[:200]
    return singular


async def add_product_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return ConversationHandler.END
    context.user_data["new_product"] = {}
    context.user_data.pop("add_cat_key", None)

    target = update.message
    if update.callback_query:
        await update.callback_query.answer()
        target = update.callback_query.message

    await target.reply_text(
        "Select the item category (or /cancel to abort):",
        reply_markup=_category_selection_keyboard(),
    )
    return ADD_CATEGORY


async def add_product_category_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return ConversationHandler.END

    query = update.callback_query
    await query.answer()
    data = query.data or ""
    if data == "addcat:cancel":
        context.user_data.pop("new_product", None)
        context.user_data.pop("add_cat_key", None)
        await query.message.reply_text("Product creation cancelled.")
        return ConversationHandler.END

    cat_key = data.split(":", 1)[1]
    cfg = CATEGORY_CONFIG.get(cat_key)
    if not cfg:
        await query.message.reply_text("Unknown category. Please choose one of the buttons above.")
        return ADD_CATEGORY

    context.user_data["add_cat_key"] = cat_key
    context.user_data["new_product"] = {"category_name": cfg["category_name"]}
    first_state = cfg["steps"][0]
    await query.message.reply_text(
        f"Category selected: {cfg['category_name']}\n{_prompt_for_state(first_state, cat_key)}"
    )
    return first_state


async def add_product_brand(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    brand = update.message.text.strip()
    if not brand:
        await update.message.reply_text("Please enter the shoe brand / name:")
        return ADD_BRAND
    context.user_data["new_product"]["brand"] = brand
    context.user_data["new_product"]["name"] = brand
    return await _advance_step(update.message, context, ADD_BRAND)


async def add_product_size(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_product"]["size"] = update.message.text.strip()
    return await _advance_step(update.message, context, ADD_SIZE)


async def add_product_skip_size(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_product"]["size"] = "One Size"
    return await _advance_step(update.message, context, ADD_SIZE)


async def add_product_color(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_product"]["color"] = update.message.text.strip()
    return await _advance_step(update.message, context, ADD_COLOR)


async def add_product_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw = update.message.text.strip().replace(",", "")
    try:
        val = Decimal(raw)
        if val <= 0:
            raise InvalidOperation()
    except (InvalidOperation, ValueError):
        await update.message.reply_text("Invalid price. Enter a positive number in ETB (e.g. 950):")
        return ADD_PRICE

    context.user_data["new_product"]["price"] = str(val)
    return await _advance_step(update.message, context, ADD_PRICE)


async def add_product_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_product"]["description"] = update.message.text.strip()
    return await _advance_step(update.message, context, ADD_DESCRIPTION)


async def add_product_skip_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    payload = context.user_data.get("new_product", {})
    brand = payload.get("brand") or ""
    color = payload.get("color") or ""
    size = payload.get("size") or ""
    details = ", ".join(part for part in (color, f"Size {size}" if size else "") if part)
    payload["description"] = f"{brand} ({details})" if brand and details else brand
    return await _advance_step(update.message, context, ADD_DESCRIPTION)


async def _finalize_product_creation(update: Update, context: ContextTypes.DEFAULT_TYPE, photo_bytes: bytes | None) -> int:
    admin_id = update.effective_user.id
    cat_key = context.user_data.get("add_cat_key", "hoodie")
    payload = dict(context.user_data.get("new_product", {}))
    payload.setdefault("size", "")
    payload.setdefault("color", "")
    payload.setdefault("brand", "")
    payload.setdefault("description", "")
    if not (payload.get("name") or "").strip():
        payload["name"] = _derive_product_name(payload, cat_key)
    payload["stock_quantity"] = 1
    payload["availability_status"] = "available"

    try:
        created = await _api_call(api.post, "/admin/products/", admin_id, json=payload)
        if photo_bytes:
            await _api_call(api.upload_product_image, created["id"], admin_id, photo_bytes)
        summary_parts = [f"ETB {created['price']}"]
        if created.get("size"):
            summary_parts.append(f"Size {created['size']}")
        if created.get("color"):
            summary_parts.append(created["color"])
        await update.message.reply_text(
            f"Product created in {payload['category_name']}: {created['name']} ({', '.join(summary_parts)})."
        )
    except Exception as exc:
        await update.message.reply_text(f"Failed to create product: {exc}")
    context.user_data.pop("new_product", None)
    context.user_data.pop("add_cat_key", None)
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
    context.user_data.pop("add_cat_key", None)
    await update.message.reply_text("Product creation cancelled.")
    return ConversationHandler.END


# /editproduct and inline Edit ConversationHandler
def _edit_fields_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Name", callback_data="editfield:name"),
                InlineKeyboardButton("Brand", callback_data="editfield:brand"),
            ],
            [
                InlineKeyboardButton("Price", callback_data="editfield:price"),
                InlineKeyboardButton("Size", callback_data="editfield:size"),
            ],
            [
                InlineKeyboardButton("Color", callback_data="editfield:color"),
                InlineKeyboardButton("Category", callback_data="editfield:category"),
            ],
            [
                InlineKeyboardButton("Condition", callback_data="editfield:condition"),
                InlineKeyboardButton("Description", callback_data="editfield:description"),
            ],
            [
                InlineKeyboardButton("Status", callback_data="editfield:status"),
                InlineKeyboardButton("Stock", callback_data="editfield:stock"),
            ],
            [
                InlineKeyboardButton("Update Photo", callback_data="editfield:photo"),
            ],
            [
                InlineKeyboardButton("Done Editing", callback_data="edit_done"),
            ],
        ]
    )


def _edit_category_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Hoodie", callback_data="editcat:hoodie"),
                InlineKeyboardButton("Trouser", callback_data="editcat:trouser"),
                InlineKeyboardButton("T-Shirt", callback_data="editcat:tshirt"),
            ],
            [
                InlineKeyboardButton("Shoe", callback_data="editcat:shoe"),
                InlineKeyboardButton("Bags", callback_data="editcat:bags"),
                InlineKeyboardButton("Others", callback_data="editcat:others"),
            ],
            [InlineKeyboardButton("Back", callback_data="editcat:back")],
        ]
    )


def _edit_condition_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(label, callback_data=f"editcond:{code}")]
        for label, code in CONDITION_OPTIONS
    ]
    rows.append([InlineKeyboardButton("Back", callback_data="editcond:back")])
    return InlineKeyboardMarkup(rows)


def _edit_status_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(label, callback_data=f"editstatus:{code}")]
        for label, code in STATUS_OPTIONS
    ]
    rows.append([InlineKeyboardButton("Back", callback_data="editstatus:back")])
    return InlineKeyboardMarkup(rows)


def _clear_edit_context(context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.pop("edit_product_id", None)
    context.user_data.pop("edit_product", None)
    context.user_data.pop("edit_field", None)


async def _send_edit_menu(target, product: dict, prefix: str = "") -> None:
    text = (
        f"{prefix}"
        f"{_format_product_text(product, include_full_description=True)}\n\n"
        f"Select a field to edit (or tap Done Editing):"
    )
    await target.reply_text(text, reply_markup=_edit_fields_keyboard())


async def _open_edit_session(target, context: ContextTypes.DEFAULT_TYPE, admin_id: int, product_id: int) -> int:
    try:
        product = await _api_call(api.get, f"/admin/products/{product_id}/", admin_id)
    except Exception as exc:
        _clear_edit_context(context)
        await target.reply_text(f"Could not load item #{product_id}: {exc}")
        return ConversationHandler.END

    context.user_data["edit_product_id"] = product_id
    context.user_data["edit_product"] = product
    context.user_data.pop("edit_field", None)
    await _send_edit_menu(target, product)
    return EDIT_MENU


async def edit_product_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return ConversationHandler.END
    query = update.callback_query
    await query.answer()
    product_id = int((query.data or "").split(":", 1)[1])
    return await _open_edit_session(query.message, context, update.effective_user.id, product_id)


async def edit_product_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return ConversationHandler.END
    args = context.args or []
    if not args or not args[0].isdigit():
        await update.message.reply_text(
            "Usage: /editproduct <product_id>\nOr run /products and tap Edit on any item."
        )
        return ConversationHandler.END
    return await _open_edit_session(update.message, context, update.effective_user.id, int(args[0]))


async def edit_product_field_select(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return ConversationHandler.END
    query = update.callback_query
    await query.answer()
    field = (query.data or "").split(":", 1)[1]
    product = context.user_data.get("edit_product") or {}
    context.user_data["edit_field"] = field

    if field == "category":
        current_cat = (product.get("category") or {}).get("name", "None")
        await query.message.reply_text(
            f"Current category: {current_cat}\nSelect new category:",
            reply_markup=_edit_category_keyboard(),
        )
        return EDIT_CATEGORY

    if field == "condition":
        current_cond = product.get("condition_display") or product.get("condition") or "Unknown"
        await query.message.reply_text(
            f"Current condition: {current_cond}\nSelect new condition:",
            reply_markup=_edit_condition_keyboard(),
        )
        return EDIT_CONDITION

    if field == "status":
        current_status = product.get("availability_display") or product.get("availability_status") or "Unknown"
        await query.message.reply_text(
            f"Current status: {current_status}\nSelect new availability status:",
            reply_markup=_edit_status_keyboard(),
        )
        return EDIT_STATUS

    if field == "photo":
        await query.message.reply_text(
            "Send the new primary photo for this item (or /back to return, /cancel to exit):"
        )
        return EDIT_PHOTO

    if field not in EDIT_FIELD_PROMPTS:
        await query.message.reply_text("Unknown field.")
        return EDIT_MENU

    current_map = {
        "name": product.get("name", ""),
        "brand": product.get("brand") or "(empty)",
        "price": f"ETB {product.get('price', '')}",
        "size": product.get("size") or "(empty)",
        "color": product.get("color") or "(empty)",
        "description": product.get("description") or "(empty)",
        "stock": str(product.get("stock_quantity", 0)),
    }
    await query.message.reply_text(
        f"Current {field}: {current_map[field]}\n{EDIT_FIELD_PROMPTS[field]}\n(Send /back to return or /cancel to exit)"
    )
    return EDIT_TEXT_VALUE


async def _apply_product_patch(
    target,
    context: ContextTypes.DEFAULT_TYPE,
    admin_id: int,
    payload: dict,
    success_label: str,
) -> int:
    product_id = context.user_data.get("edit_product_id")
    if not product_id:
        _clear_edit_context(context)
        await target.reply_text("Edit session expired. Please select Edit on the item again.")
        return ConversationHandler.END
    try:
        refreshed = await _api_call(api.patch, f"/admin/products/{product_id}/", admin_id, json=payload)
        context.user_data["edit_product"] = refreshed
        context.user_data.pop("edit_field", None)
        await _send_edit_menu(target, refreshed, prefix=f"Updated {success_label}.\n\n")
        return EDIT_MENU
    except Exception as exc:
        await target.reply_text(f"Failed to update {success_label}: {exc}")
        return EDIT_MENU


async def edit_product_text_value(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    field = context.user_data.get("edit_field")
    product_id = context.user_data.get("edit_product_id")
    if not field or not product_id:
        _clear_edit_context(context)
        await update.message.reply_text("Edit session expired. Please tap Edit on the item again.")
        return ConversationHandler.END

    text = update.message.text.strip()
    if field == "name":
        if not text:
            await update.message.reply_text("Name cannot be empty. Enter the new product name:")
            return EDIT_TEXT_VALUE
        payload = {"name": text[:200]}
    elif field == "brand":
        payload = {"brand": text[:120]}
    elif field == "size":
        payload = {"size": text[:40]}
    elif field == "color":
        payload = {"color": text[:60]}
    elif field == "description":
        payload = {"description": text}
    elif field == "price":
        raw = text.replace(",", "")
        try:
            val = Decimal(raw)
            if val < Decimal("1.00"):
                raise InvalidOperation()
        except (InvalidOperation, ValueError):
            await update.message.reply_text("Invalid price. Enter a number of at least 1.00 ETB (e.g. 950):")
            return EDIT_TEXT_VALUE
        payload = {"price": str(val)}
    elif field == "stock":
        try:
            qty = int(text)
            if qty < 0:
                raise ValueError()
        except ValueError:
            await update.message.reply_text("Invalid stock quantity. Enter a whole number 0 or greater:")
            return EDIT_TEXT_VALUE
        payload = {"stock_quantity": qty}
        current = context.user_data.get("edit_product") or {}
        if qty == 0:
            payload["availability_status"] = "sold"
        elif current.get("availability_status") == "sold":
            payload["availability_status"] = "available"
    else:
        return EDIT_MENU

    return await _apply_product_patch(update.message, context, update.effective_user.id, payload, field)


async def edit_product_clear_field(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    field = context.user_data.get("edit_field")
    if field not in ("brand", "size", "color", "description"):
        await update.message.reply_text(f"Field '{field}' cannot be cleared. Enter a value or send /back:")
        return EDIT_TEXT_VALUE
    return await _apply_product_patch(update.message, context, update.effective_user.id, {field: ""}, field)


async def edit_product_back_from_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    product = context.user_data.get("edit_product")
    context.user_data.pop("edit_field", None)
    if not product:
        _clear_edit_context(context)
        return ConversationHandler.END
    await _send_edit_menu(update.message, product)
    return EDIT_MENU


async def edit_product_category_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return ConversationHandler.END
    query = update.callback_query
    await query.answer()
    cat_key = (query.data or "").split(":", 1)[1]
    if cat_key == "back":
        await _send_edit_menu(query.message, context.user_data.get("edit_product") or {})
        return EDIT_MENU
    cfg = CATEGORY_CONFIG.get(cat_key)
    if not cfg:
        await query.message.reply_text("Unknown category.")
        return EDIT_CATEGORY
    return await _apply_product_patch(
        query.message,
        context,
        update.effective_user.id,
        {"category_name": cfg["category_name"]},
        "category",
    )


async def edit_product_condition_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return ConversationHandler.END
    query = update.callback_query
    await query.answer()
    code = (query.data or "").split(":", 1)[1]
    if code == "back":
        await _send_edit_menu(query.message, context.user_data.get("edit_product") or {})
        return EDIT_MENU
    return await _apply_product_patch(
        query.message,
        context,
        update.effective_user.id,
        {"condition": code},
        "condition",
    )


async def edit_product_status_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not _is_authorized(update):
        await _reject_unauthorized(update)
        return ConversationHandler.END
    query = update.callback_query
    await query.answer()
    code = (query.data or "").split(":", 1)[1]
    if code == "back":
        await _send_edit_menu(query.message, context.user_data.get("edit_product") or {})
        return EDIT_MENU
    current_stock = int((context.user_data.get("edit_product") or {}).get("stock_quantity") or 0)
    payload = {
        "availability_status": code,
        "stock_quantity": max(current_stock, 1) if code == "available" else 0,
    }
    return await _apply_product_patch(
        query.message,
        context,
        update.effective_user.id,
        payload,
        "status",
    )


async def edit_product_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    product_id = context.user_data.get("edit_product_id")
    if not product_id:
        _clear_edit_context(context)
        await update.message.reply_text("Edit session expired. Please tap Edit on the item again.")
        return ConversationHandler.END
    admin_id = update.effective_user.id
    photo = update.message.photo[-1]
    tg_file = await photo.get_file()
    buf = io.BytesIO()
    await tg_file.download_to_memory(buf)
    try:
        await _api_call(api.upload_product_image, product_id, admin_id, buf.getvalue())
        refreshed = await _api_call(api.get, f"/admin/products/{product_id}/", admin_id)
        context.user_data["edit_product"] = refreshed
        context.user_data.pop("edit_field", None)
        await _send_edit_menu(update.message, refreshed, prefix="Primary photo updated.\n\n")
    except Exception as exc:
        await update.message.reply_text(f"Failed to upload photo: {exc}")
    return EDIT_MENU


async def edit_product_done(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    product = context.user_data.get("edit_product")
    _clear_edit_context(context)
    name = product["name"] if product else "item"
    await query.edit_message_text(f"Finished editing {name}.")
    return ConversationHandler.END


async def edit_product_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    _clear_edit_context(context)
    await update.message.reply_text("Product editing cancelled.")
    return ConversationHandler.END


async def _exit_conv_to_action(update: Update, context: ContextTypes.DEFAULT_TYPE, action) -> int:
    context.user_data.pop("new_product", None)
    context.user_data.pop("add_cat_key", None)
    _clear_edit_context(context)
    await action(update, context)
    return ConversationHandler.END


async def _conv_to_products(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    return await _exit_conv_to_action(update, context, cmd_products)


async def _conv_to_pending(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    return await _exit_conv_to_action(update, context, cmd_pending)


async def _conv_to_orders(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    return await _exit_conv_to_action(update, context, cmd_orders)


async def _conv_to_payments(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    return await _exit_conv_to_action(update, context, cmd_payments)


async def _conv_to_sales(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    return await _exit_conv_to_action(update, context, cmd_sales)


async def _conv_to_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    return await _exit_conv_to_action(update, context, cmd_menu)


async def _conv_to_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    return await _exit_conv_to_action(update, context, cmd_help)


def _menu_navigation_fallbacks() -> list:
    return [
        MessageHandler(filters.Regex(f"^{MENU_BTN_PRODUCTS}$"), _conv_to_products),
        MessageHandler(filters.Regex(f"^{MENU_BTN_PENDING}$"), _conv_to_pending),
        MessageHandler(filters.Regex(f"^{MENU_BTN_ORDERS}$"), _conv_to_orders),
        MessageHandler(filters.Regex(f"^{MENU_BTN_PAYMENTS}$"), _conv_to_payments),
        MessageHandler(filters.Regex(f"^{MENU_BTN_SALES}$"), _conv_to_sales),
        MessageHandler(filters.Regex(f"^{MENU_BTN_MENU}$"), _conv_to_menu),
        MessageHandler(filters.Regex(f"^{MENU_BTN_HELP}$"), _conv_to_help),
    ]


async def _post_init(app: Application) -> None:
    try:
        await app.bot.set_my_commands(BOT_COMMANDS)
        await app.bot.set_chat_menu_button(menu_button=MenuButtonCommands())
    except Exception as exc:
        logger.warning("Failed to configure Telegram menu button/commands: %s", exc)


def build_application() -> Application:
    if not BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set.")

    app = Application.builder().token(BOT_TOKEN).post_init(_post_init).build()

    add_product_conv = ConversationHandler(
        entry_points=[
            CommandHandler("addproduct", add_product_start),
            CallbackQueryHandler(add_product_start, pattern="^menu:addproduct$"),
            MessageHandler(filters.Regex(f"^{MENU_BTN_ADD}$"), add_product_start),
        ],
        states={
            ADD_CATEGORY: [CallbackQueryHandler(add_product_category_button, pattern="^addcat:")],
            ADD_BRAND: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_brand)],
            ADD_SIZE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_size),
                CommandHandler("skip", add_product_skip_size),
            ],
            ADD_COLOR: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_color)],
            ADD_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_price)],
            ADD_DESCRIPTION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, add_product_description),
                CommandHandler("skip", add_product_skip_description),
            ],
            ADD_PHOTO: [
                MessageHandler(filters.PHOTO, add_product_photo),
                CommandHandler("skip", add_product_skip_photo),
            ],
        },
        fallbacks=[CommandHandler("cancel", add_product_cancel), *_menu_navigation_fallbacks()],
        allow_reentry=True,
    )

    edit_product_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(edit_product_start, pattern=r"^product_edit_menu:\d+$"),
            CommandHandler("editproduct", edit_product_command),
        ],
        states={
            EDIT_MENU: [
                CallbackQueryHandler(edit_product_field_select, pattern=r"^editfield:"),
                CallbackQueryHandler(edit_product_done, pattern=r"^edit_done$"),
            ],
            EDIT_TEXT_VALUE: [
                CommandHandler("clear", edit_product_clear_field),
                CommandHandler("back", edit_product_back_from_input),
                MessageHandler(filters.TEXT & ~filters.COMMAND, edit_product_text_value),
            ],
            EDIT_CATEGORY: [CallbackQueryHandler(edit_product_category_button, pattern=r"^editcat:")],
            EDIT_CONDITION: [CallbackQueryHandler(edit_product_condition_button, pattern=r"^editcond:")],
            EDIT_STATUS: [CallbackQueryHandler(edit_product_status_button, pattern=r"^editstatus:")],
            EDIT_PHOTO: [
                CommandHandler("back", edit_product_back_from_input),
                MessageHandler(filters.PHOTO, edit_product_photo),
            ],
        },
        fallbacks=[
            CommandHandler("cancel", edit_product_cancel),
            CallbackQueryHandler(edit_product_done, pattern=r"^edit_done$"),
            *_menu_navigation_fallbacks(),
        ],
        allow_reentry=True,
    )

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("menu", cmd_menu))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("orders", cmd_orders))
    app.add_handler(CommandHandler("pending", cmd_pending))
    app.add_handler(CommandHandler("payments", cmd_payments))
    app.add_handler(CommandHandler("products", cmd_products))
    app.add_handler(CommandHandler("sales", cmd_sales))
    app.add_handler(add_product_conv)
    app.add_handler(edit_product_conv)
    app.add_handler(MessageHandler(filters.Regex(f"^{MENU_BTN_PRODUCTS}$"), cmd_products))
    app.add_handler(MessageHandler(filters.Regex(f"^{MENU_BTN_PENDING}$"), cmd_pending))
    app.add_handler(MessageHandler(filters.Regex(f"^{MENU_BTN_ORDERS}$"), cmd_orders))
    app.add_handler(MessageHandler(filters.Regex(f"^{MENU_BTN_PAYMENTS}$"), cmd_payments))
    app.add_handler(MessageHandler(filters.Regex(f"^{MENU_BTN_SALES}$"), cmd_sales))
    app.add_handler(MessageHandler(filters.Regex(f"^{MENU_BTN_MENU}$"), cmd_menu))
    app.add_handler(MessageHandler(filters.Regex(f"^{MENU_BTN_HELP}$"), cmd_help))
    app.add_handler(CallbackQueryHandler(handle_callback))
    return app


def _start_health_server_if_port_set() -> None:
    """Bind an HTTP health endpoint when hosted on platforms that require $PORT (e.g., Render/Koyeb)."""
    port_raw = os.getenv("PORT", "").strip()
    if not port_raw or not port_raw.isdigit():
        return
    port = int(port_raw)

    class _HealthHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, format, *args):
            return

    server = ThreadingHTTPServer(("0.0.0.0", port), _HealthHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    logger.info("Bot health server listening on 0.0.0.0:%s", port)


if __name__ == "__main__":
    _start_health_server_if_port_set()
    application = build_application()
    application.run_polling(allowed_updates=Update.ALL_TYPES)
