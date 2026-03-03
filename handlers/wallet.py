from aiogram import Router
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from decimal import Decimal

import config
from services.botConfig import BotConfig

router = Router()

from services.payments import PaymentsService




def main_menu_keyboard(user_id=0) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="🛒 Sklep", callback_data="menu:shop")],
        [InlineKeyboardButton(text="💼 Portfel", callback_data="menu:wallet")],
        [InlineKeyboardButton(text="📦 Zamówienia", callback_data="menu:orders")]
    ]

    if user_id in BotConfig.admin_ids():
        buttons.append([InlineKeyboardButton(text="⚙️ Admin", callback_data="admin:menu")])

    return InlineKeyboardMarkup(inline_keyboard=buttons)

# --- STATES ---
class WalletStates(StatesGroup):
    choosing_coin = State()
    entering_amount = State()

# --- KEYBOARDS ---
def coins_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="BTC", callback_data="coin:BTC")],
            [InlineKeyboardButton(text="LTC", callback_data="coin:LTC")],
            [InlineKeyboardButton(text="ETH", callback_data="coin:ETH")],
            [InlineKeyboardButton(text="⬅️ Cofnij", callback_data="wallet:back_to_menu")]
        ]
    )

def back_to_coins_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Cofnij", callback_data="wallet:back_to_coins")]
        ]
    )

# --- MENU PORTFELA ---
@router.callback_query(lambda c: c.data == "menu:wallet")
async def wallet_menu(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_caption(
        caption="💰 Wybierz kryptowalutę:",
        reply_markup=coins_keyboard()
    )
    await state.set_state(WalletStates.choosing_coin)
    await call.answer()

# --- COFNIJ DO MENU GŁÓWNEGO ---
@router.callback_query(lambda c: c.data == "wallet:back_to_menu")
async def wallet_back_to_menu(call: CallbackQuery, state: FSMContext, **kwargs):
    await state.clear()
    await state.clear()
    await call.message.delete()
    users_repo = kwargs['users_repo']
    user = await users_repo.get_user(call.from_user.id)
    await call.message.answer_photo(
        photo=BotConfig.menu_image_id(),
        caption=(
            f"👤 Twoje ID: <b>{call.from_user.id}</b>\n"
            f"💵 Saldo: <b>{user.balance:.2f} PLN</b>\n\n\n"
            f"<b>✨ {BotConfig.bot_name()}</b>"
        ),
        reply_markup=main_menu_keyboard(call.from_user.id),
        parse_mode="HTML"
    )
    await call.answer()
    await call.message.delete()

    return


# --- WYBÓR COINA ---
@router.callback_query(lambda c: c.data.startswith("coin:"))
async def choose_coin(call: CallbackQuery, state: FSMContext):
    coin = call.data.split(":")[1]
    await state.update_data(selected_coin=coin)

    await call.message.edit_caption(
        caption=f"💸 Wybrałeś {coin}.\n\nWpisz kwotę w PLN:",
        reply_markup=back_to_coins_keyboard()
    )
    await state.set_state(WalletStates.entering_amount)
    await call.answer()

# --- COFNIJ DO WYBORU COINA ---
@router.callback_query(lambda c: c.data == "wallet:back_to_coins")
async def back_to_coins(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_caption(
        caption="💰 Wybierz kryptowalutę:",
        reply_markup=coins_keyboard()
    )
    await state.set_state(WalletStates.choosing_coin)
    await call.answer()

# --- WPISYWANIE KWOTY ---
@router.message(WalletStates.entering_amount)
async def enter_amount(message: Message, state: FSMContext):
    data = await state.get_data()
    if "selected_coin" not in data:
        return

    try:
        amount = Decimal(message.text.replace(",", "."))
    except Exception:
        await message.answer("❌ Niepoprawna kwota.")
        return

    coin = data["selected_coin"]

    try:
        payment = await PaymentsService.create_crypto_payment(
            user_id=message.from_user.id,
            bot_id=config.BOT_ID,
            crypto=coin,
            amount_fiat=amount
        )
    except ValueError:
        await message.answer(f"❌ Kwota {amount} jest mniejsza niż minimalna")
        return
    except Exception as e:
        await message.answer("❌ Błąd przy tworzeniu płatności.")
        print("PAYMENT ERROR:", e)
        return

    await message.answer(
        f"💰 *Wpłata {payment['currency']}*\n\n"
        f"Kwota: `{payment['amount_crypto']}` {payment['currency']}\n"
        f"Adres: `{payment['address']}`\n\n"
        f"ID: `{payment['payment_id']}`",
        parse_mode="Markdown"
    )

    await state.clear()
