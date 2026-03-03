from aiogram import Router
from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)
from aiogram.filters import Command

import config

from services.botConfig import BotConfig

from db.bot import BotRepository

router = Router()

first_time = True



def main_menu_keyboard(user_id=0) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="🛒 Sklep", callback_data="menu:shop")],
        [InlineKeyboardButton(text="💼 Portfel", callback_data="menu:wallet")],
        [InlineKeyboardButton(text="📦 Zamówienia", callback_data="menu:orders")]
    ]

    if user_id in BotConfig.admin_ids():
        buttons.append([InlineKeyboardButton(text="⚙️ Admin", callback_data="admin:menu")])

    return InlineKeyboardMarkup(inline_keyboard=buttons)

@router.message(Command("start"))
async def start_handler(message: Message, **data):

    if BotConfig.check_is_first_start():

        await message.reply(
            text="🎉 Gratulacje! Udało ci się odpalić swój sklep\n\nTeraz ustaw zdjęcie, które będzie w głownym menu wpisując /set_photo oraz skonfiguruj informacje w panelu bota w ShopifierBot\n\nPo udanej konfiguracji wpisz /reload i ponownie wpisz /start"
        )
        await BotRepository.change_first_start(bot_id=config.BOT_ID)


    users_repo = data['users_repo']
    await users_repo.add_user(message.from_user.id)


    user_info = await users_repo.get_user(message.from_user.id)

    await message.answer_photo(
        photo=BotConfig.menu_image_id(),
        caption=(
            f"👤 Twoje ID: <b>{message.from_user.id}</b>\n"
            f"💵 Saldo: <b>{user_info.balance:.2f} PLN</b>\n\n\n"
            f"<b>✨ {BotConfig.bot_name()}</b>"
        ),
        reply_markup=main_menu_keyboard(message.from_user.id),
        parse_mode="HTML"
    )


@router.callback_query(lambda c: c.data.startswith("menu:back_to_start"))
async def back_to_start(message: Message, **data):

    users_repo = data['users_repo']
    await users_repo.add_user(message.from_user.id)


    user_info = await users_repo.get_user(message.from_user.id)


    await message.answer_photo(
        photo=BotConfig.menu_image_id(),
        caption=(
            f"👤 Twoje ID: <b>{message.from_user.id}</b>\n"
            f"💵 Saldo: <b>{user_info.balance:.2f} PLN</b>\n\n\n"
            f"<b>✨ {BotConfig.bot_name()}</b>"
        ),
        reply_markup=main_menu_keyboard(message.from_user.id),
        parse_mode="HTML"
    )
