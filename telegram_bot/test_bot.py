import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

os.environ.setdefault("TELEGRAM_BOT_TOKEN", "123456:TEST_TOKEN")
os.environ.setdefault("TELEGRAM_ADMIN_IDS", "999001")
os.environ.setdefault("TELEGRAM_BOT_API_SECRET", "test-secret")

import bot  # noqa: E402
from api_client import DjangoAPIClient  # noqa: E402


def _sample_product(pid=7, status="available", stock=1):
    return {
        "id": pid,
        "name": "Vintage Navy Hoodie",
        "brand": "Champion",
        "category": {"id": 1, "name": "Hoodies", "slug": "hoodies"},
        "price": "950.00",
        "size": "L",
        "color": "Deep Navy",
        "condition": "excellent",
        "condition_display": "Excellent",
        "stock_quantity": stock,
        "availability_status": status,
        "availability_display": status.capitalize(),
        "description": "Soft fleece pullover",
    }


def _make_callback_update(data: str, user_id: int = 999001):
    message = MagicMock()
    message.reply_text = AsyncMock()
    query = MagicMock()
    query.data = data
    query.answer = AsyncMock()
    query.edit_message_text = AsyncMock()
    query.message = message
    update = MagicMock()
    update.effective_user = SimpleNamespace(id=user_id)
    update.callback_query = query
    update.message = None
    return update, query, message


def _make_message_update(text: str, user_id: int = 999001, args=None):
    message = MagicMock()
    message.text = text
    message.reply_text = AsyncMock()
    update = MagicMock()
    update.effective_user = SimpleNamespace(id=user_id)
    update.message = message
    update.callback_query = None
    context = MagicMock()
    context.user_data = {}
    context.args = args or []
    return update, context, message


class TestTelegramBotEditDelete(unittest.IsolatedAsyncioTestCase):
    async def test_products_list_includes_edit_and_delete_buttons(self):
        target = MagicMock()
        target.reply_text = AsyncMock()
        payload = {"count": 1, "next": None, "previous": None, "results": [_sample_product()]}

        with patch.object(bot.api, "get", return_value=payload) as mock_get:
            await bot._send_products_list(target, 999001, availability="all", page=1)

        mock_get.assert_called_once_with("/admin/products/", 999001, params={"page": 1, "page_size": 5})
        self.assertEqual(target.reply_text.await_count, 2)
        first_call_kwargs = target.reply_text.await_args_list[0].kwargs
        keyboard = first_call_kwargs["reply_markup"].inline_keyboard
        callbacks = [btn.callback_data for row in keyboard for btn in row]
        self.assertIn("product_edit_menu:7", callbacks)
        self.assertIn("product_delete_confirm:7", callbacks)
        self.assertIn("product_toggle_status:7:sold", callbacks)

    async def test_delete_confirm_cancel_and_execute(self):
        product = _sample_product()
        update, query, msg = _make_callback_update("product_delete_confirm:7")
        msg.text = "#7 - Vintage Navy Hoodie [Hoodies]\nPrice: ETB 950.00"
        await bot.handle_callback(update, MagicMock())
        query.edit_message_text.assert_awaited_once()
        self.assertIn("Are you sure you want to delete", query.edit_message_text.await_args.args[0])
        self.assertIn("#7 - Vintage Navy Hoodie", query.edit_message_text.await_args.args[0])

        update_cancel, query_cancel, _ = _make_callback_update("product_delete_cancel:7")
        with patch.object(bot.api, "get", return_value=product):
            await bot.handle_callback(update_cancel, MagicMock())
        self.assertIn("#7 - Vintage Navy Hoodie", query_cancel.edit_message_text.await_args.args[0])

        update_exec, query_exec, _ = _make_callback_update("product_delete_execute:7")
        with patch.object(bot.api, "delete", return_value=None) as mock_del:
            await bot.handle_callback(update_exec, MagicMock())
        mock_del.assert_called_once_with("/admin/products/7/", 999001)
        self.assertIn("Deleted item #7", query_exec.edit_message_text.await_args.args[0])

    async def test_delete_failure_restores_card_and_reports_error(self):
        product = _sample_product()
        update, query, msg = _make_callback_update("product_delete_execute:7")
        with (
            patch.object(bot.api, "get", return_value=product),
            patch.object(bot.api, "delete", side_effect=RuntimeError("linked to existing orders")),
        ):
            await bot.handle_callback(update, MagicMock())
        self.assertIn("#7 - Vintage Navy Hoodie", query.edit_message_text.await_args.args[0])
        self.assertIn("linked to existing orders", msg.reply_text.await_args.args[0])

    async def test_edit_flow_updates_price_and_condition(self):
        product = _sample_product()
        updated = _sample_product()
        updated["price"] = "1100.00"
        updated["condition"] = "like_new"
        updated["condition_display"] = "Like New"

        update_start, _, msg_start = _make_callback_update("product_edit_menu:7")
        context = MagicMock()
        context.user_data = {}

        with patch.object(bot.api, "get", return_value=product):
            state = await bot.edit_product_start(update_start, context)
        self.assertEqual(state, bot.EDIT_MENU)
        self.assertEqual(context.user_data["edit_product_id"], 7)
        self.assertIn("Select a field to edit", msg_start.reply_text.await_args.args[0])

        update_field, _, msg_field = _make_callback_update("editfield:price")
        state = await bot.edit_product_field_select(update_field, context)
        self.assertEqual(state, bot.EDIT_TEXT_VALUE)
        self.assertIn("Current price", msg_field.reply_text.await_args.args[0])

        update_val, _, msg_val = _make_message_update("1100")
        with (
            patch.object(bot.api, "patch", return_value=updated) as mock_patch,
            patch.object(bot.api, "get", return_value=updated),
        ):
            state = await bot.edit_product_text_value(update_val, context)
        self.assertEqual(state, bot.EDIT_MENU)
        mock_patch.assert_called_once_with("/admin/products/7/", 999001, json={"price": "1100"})
        self.assertIn("Updated price.", msg_val.reply_text.await_args.args[0])

        update_cond, _, msg_cond = _make_callback_update("editcond:like_new")
        with (
            patch.object(bot.api, "patch", return_value=updated) as mock_patch_cond,
            patch.object(bot.api, "get", return_value=updated),
        ):
            state = await bot.edit_product_condition_button(update_cond, context)
        self.assertEqual(state, bot.EDIT_MENU)
        mock_patch_cond.assert_called_once_with("/admin/products/7/", 999001, json={"condition": "like_new"})
        self.assertIn("Updated condition.", msg_cond.reply_text.await_args.args[0])

        update_done, query_done, _ = _make_callback_update("edit_done")
        state = await bot.edit_product_done(update_done, context)
        self.assertEqual(state, bot.ConversationHandler.END)
        self.assertIn("Finished editing", query_done.edit_message_text.await_args.args[0])

    def test_api_client_extracts_detail_on_error(self):
        client = DjangoAPIClient()
        bad_resp = MagicMock()
        bad_resp.ok = False
        bad_resp.json.return_value = {"detail": "Cannot delete this product."}
        with patch.object(client.session, "delete", return_value=bad_resp):
            with self.assertRaises(RuntimeError) as ctx:
                client.delete("/admin/products/7/", 999001)
        self.assertEqual(str(ctx.exception), "Cannot delete this product.")

    async def test_start_sets_reply_menu_keyboard_and_commands(self):
        update, context, msg = _make_message_update("/start")
        await bot.cmd_start(update, context)
        msg.reply_text.assert_awaited_once()
        markup = msg.reply_text.await_args.kwargs["reply_markup"]
        labels = [btn.text for row in markup.keyboard for btn in row]
        self.assertIn(bot.MENU_BTN_PRODUCTS, labels)
        self.assertIn(bot.MENU_BTN_ADD, labels)
        self.assertIn(bot.MENU_BTN_PENDING, labels)
        self.assertIn(bot.MENU_BTN_ORDERS, labels)
        self.assertIn(bot.MENU_BTN_PAYMENTS, labels)
        self.assertIn(bot.MENU_BTN_SALES, labels)
        self.assertIn(bot.MENU_BTN_MENU, labels)
        self.assertIn(bot.MENU_BTN_HELP, labels)
        command_names = [c.command for c in bot.BOT_COMMANDS]
        self.assertIn("products", command_names)
        self.assertIn("addproduct", command_names)
        self.assertIn("menu", command_names)


if __name__ == "__main__":
    unittest.main()
