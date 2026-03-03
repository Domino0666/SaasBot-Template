from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

import config

from db.bot import BotRepository

from aiogram.fsm.state import State, StatesGroup

from services.botConfig import BotConfig

class FileIdState(StatesGroup):
    waiting_for_photo = State()


router = Router()

@router.message(Command("fileid"))
async def fileid_command(message: Message, state: FSMContext):
    admins_ids = BotConfig.admin_ids()

    if message.from_user.id not in admins_ids:
        return

    await state.set_state(FileIdState.waiting_for_photo)
    await message.answer("📸 Wyślij teraz zdjęcie, a zwrócę jego file_id")

@router.message(FileIdState.waiting_for_photo)
async def get_photo_file_id(message: Message, state: FSMContext):
    if not message.photo:
        await message.answer("❌ To nie jest zdjęcie, spróbuj jeszcze raz")
        return

    photo = message.photo[-1]  # najwyższa jakość

    await message.answer(
        f"🆔 <b>file_id:</b>\n<code>{photo.file_id}</code>",
        parse_mode="HTML"
    )

    await state.clear()
