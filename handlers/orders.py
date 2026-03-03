from aiogram import Router
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
import math

from html import escape

router = Router()

PER_PAGE = 8

# --- KEYBOARDS ---
def orders_list_keyboard(orders, page: int, total_pages: int):
    buttons = []

    for o in orders:
        buttons.append([
            InlineKeyboardButton(
                text=f"{o.product_name} |  {o.created_at.strftime('%Y-%m-%d')}",
                callback_data=f"orders:view:{o.id}"
            )
        ])

    nav = []
    if page > 1:
        nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"orders:page:{page-1}"))
    InlineKeyboardButton(text=f"{page}/{total_pages}", callback_data="noop")
    if page < total_pages:
        nav.append(InlineKeyboardButton(text="➡️", callback_data=f"orders:page:{page+1}"))

    buttons.append(nav)
    buttons.append([InlineKeyboardButton(text="⬅️ Powrót", callback_data="orders:back_menu")])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def order_details_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❌ Zamknij", callback_data="orders:close")]
        ]
    )

# --- HANDLERS ---
@router.callback_query(lambda c: c.data == "menu:orders")
async def orders_menu(call: CallbackQuery, **kwargs):
    orders_repo = kwargs["orders_repo"]
    user_id = call.from_user.id

    total = await orders_repo.count_by_user(user_id)
    if total == 0:
        await call.answer("❌ Brak zamówień", show_alert=True)
        return

    total_pages = math.ceil(total / PER_PAGE)
    orders = await orders_repo.get_by_user_paginated(user_id, PER_PAGE, 0)

    await call.message.edit_caption(
        caption="📦 Twoje zamówienia:",
        reply_markup=orders_list_keyboard(orders, 1, total_pages)
    )
    await call.answer()


@router.callback_query(lambda c: c.data.startswith("orders:page:"))
async def orders_page(call: CallbackQuery, **kwargs):
    page = int(call.data.split(":")[-1])
    orders_repo = kwargs["orders_repo"]
    user_id = call.from_user.id

    total = await orders_repo.count_by_user(user_id)
    total_pages = math.ceil(total / PER_PAGE)

    offset = (page - 1) * PER_PAGE
    orders = await orders_repo.get_by_user_paginated(user_id, PER_PAGE, offset)

    await call.message.edit_caption(
        caption="📦 Twoje zamówienia:",
        reply_markup=orders_list_keyboard(orders, page, total_pages)
    )
    await call.answer()


@router.callback_query(lambda c: c.data.startswith("orders:view:"))
async def view_order(call: CallbackQuery, **kwargs):
    order_id = int(call.data.split(":")[-1])
    orders_repo = kwargs["orders_repo"]

    order = await orders_repo.get_by_id(order_id)
    if not order:
        await call.answer("❌ Zamówienie nie istnieje", show_alert=True)
        return

    await call.message.answer(
        f"📦 <b>{escape(order.product_name)}</b>\n\n"
        f"💰 Cena: {order.price} PLN\n"
        f"📅 Data: {order.created_at}\n\n"
        f"🔑 <code>{escape(order.stock_value)}</code>",
        reply_markup=order_details_keyboard(),
        parse_mode="HTML"
    )
    await call.answer()


@router.callback_query(lambda c: c.data == "orders:close")
async def close_order(call: CallbackQuery):
    await call.message.delete()
    await call.answer()


@router.callback_query(lambda c: c.data == "orders:back_menu")
async def orders_back_menu(call: CallbackQuery):
    await call.answer()
    await call.message.delete()
