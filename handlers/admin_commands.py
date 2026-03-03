# handlers/delete.py
from aiogram import Router, types
from aiogram.types import Message
from aiogram.filters import Command

from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

import config
from db.categories import CategoryRepository
from db.products import ProductRepository
from db.stock import StockRepository
from db.bot import BotRepository
from db.users import UsersRepository

from services.botConfig import BotConfig


router = Router()


# --- HELPERS ---
def is_admin(user_id: int) -> bool:
    return user_id in BotConfig.admin_ids()


# --- KOMENDA DELETE CATEGORY ---
@router.message(Command("delete_category"))
async def delete_category_cmd(message: Message, categories_repo: CategoryRepository,
                              products_repo: ProductRepository,
                              stock_repo: StockRepository):
    if not is_admin(message.from_user.id):
        await message.reply("❌ Brak uprawnień")
        return

    try:
        category_id = int(message.text.split()[1])
    except (IndexError, ValueError):
        await message.reply("❌ Użycie: /delete_category <id_kategorii>")
        return

    # Usuń produkty i stock
    product_ids = await products_repo.get_by_category_ids(category_id)
    for pid in product_ids:
        await stock_repo.delete_by_product(pid)
        await products_repo.delete(pid)

    # Usuń kategorię
    await categories_repo.delete(category_id)
    await message.reply(f"✅ Kategoria ID {category_id} oraz wszystkie produkty i stock zostały usunięte.")


# --- KOMENDA DELETE PRODUCT ---
@router.message(Command("delete_product"))
async def delete_product_cmd(message: Message, products_repo: ProductRepository,
                             stock_repo: StockRepository):
    if not is_admin(message.from_user.id):
        await message.reply("❌ Brak uprawnień")
        return

    try:
        product_id = int(message.text.split()[1])
    except (IndexError, ValueError):
        await message.reply("❌ Użycie: /delete_product <id_produktu>")
        return

    # Usuń stock produktu
    await stock_repo.delete_by_product(product_id)
    # Usuń produkt
    await products_repo.delete(product_id)
    await message.reply(f"✅ Produkt ID {product_id} oraz jego stock zostały usunięte.")


# --- KOMENDA DELETE STOCK ---
@router.message(Command("delete_stock"))
async def delete_stock_cmd(message: Message, stock_repo: StockRepository):
    if not is_admin(message.from_user.id):
        await message.reply("❌ Brak uprawnień")
        return

    try:
        stock_id = int(message.text.split()[1])
    except (IndexError, ValueError):
        await message.reply("❌ Użycie: /delete_stock <id_stocku>")
        return

    await stock_repo.delete(stock_id)
    await message.reply(f"✅ Stock ID {stock_id} został usunięty.")

# FSM: oczekiwanie na zdjęcie
class SetPhotoState(StatesGroup):
    waiting_for_photo = State()


@router.message(Command("set_photo"))
async def cmd_set_photo(message: types.Message, state: FSMContext):
    print("Admin IDs:", BotConfig.admin_ids())
    if message.from_user.id not in BotConfig.admin_ids():
        return

    await state.set_state(SetPhotoState.waiting_for_photo)
    await message.reply("📸 Wyślij teraz zdjęcie dla menu głównego bota.")


@router.message(SetPhotoState.waiting_for_photo)
async def receive_photo(message: types.Message, state: FSMContext):
    if not message.photo:
        await message.reply("❌ Wyślij zdjęcie, a nie tekst!")
        return

    file_id = message.photo[-1].file_id

    await BotRepository.update_menu_image_by_bot_id(config.BOT_ID, file_id)
    await message.reply("✅ Zdjęcie menu zostało zaktualizowane!")

    await state.clear()

@router.message(Command("reload"))
async def reload_config(message: Message):
    if message.from_user.id not in BotConfig.admin_ids():
        return

    await BotConfig.load(bot_id=config.BOT_ID)
    await message.answer("✅ Konfiguracja przeładowana")



@router.message(Command("update_balance"))
async def cmd_update_balance(message: Message):
    # tylko admin
    if message.from_user.id not in BotConfig.admin_ids():
        return

    args = message.text.split()

    if len(args) != 3:
        await message.reply(
            "❌ Użycie:\n"
            "<code>/update_balance &lt;user_id&gt; &lt;kwota&gt;</code>\n\n"
            "Przykład:\n"
            "<code>/update_balance 123456789 10</code>",
            parse_mode="HTML"
        )
        return

    try:
        user_id = int(args[1])
        amount = float(args[2])
    except ValueError:
        await message.reply("❌ Niepoprawny user_id lub kwota")
        return

    # aktualizacja salda
    await UsersRepository.update_balance(
        tg_id=user_id,
        amount=amount,
        bot_id=config.BOT_ID
    )

    sign = "+" if amount >= 0 else ""
    await message.reply(
        f"✅ Saldo użytkownika <code>{user_id}</code> zostało zmienione o {sign}{amount}",
        parse_mode="HTML"
    )

class AddMassStockState(StatesGroup):
    waiting_for_file = State()


# --- /add_mass_stock <product_id> ---
@router.message(Command("add_mass_stock"))
async def add_mass_stock_cmd(message: Message, state: FSMContext):
    if message.from_user.id not in BotConfig.admin_ids():
        await message.reply("❌ Brak uprawnień")
        return

    args = message.text.split()
    if len(args) != 2:
        await message.reply("❌ Użycie: /add_mass_stock <id_produktu>")
        return

    try:
        product_id = int(args[1])
    except ValueError:
        await message.reply("❌ ID produktu musi być liczbą")
        return

    product = await ProductRepository.get_by_id(product_id, bot_id=config.BOT_ID)
    if not product:
        await message.reply("❌ Produkt o podanym ID nie istnieje")
        return

    await state.set_state(AddMassStockState.waiting_for_file)
    await state.update_data(product_id=product_id)

    await message.reply(
        "📄 Wyślij teraz plik tekstowy (.txt)\n"
        "Każda linia = jeden stock\n\n"
        "Przykład:\n"
        "<code>login:haslo\nkey123\nkonto@example.com:pass</code>",
        parse_mode="HTML"
    )


# --- odbiór pliku ---
@router.message(AddMassStockState.waiting_for_file)
async def receive_mass_stock_file(message: Message, state: FSMContext):
    if message.from_user.id not in BotConfig.admin_ids():
        return

    if not message.document:
        await message.reply("❌ Wyślij plik tekstowy (.txt)")
        return

    data = await state.get_data()
    product_id = data["product_id"]

    # pobierz plik
    file = await message.bot.get_file(message.document.file_id)
    file_bytes = await message.bot.download_file(file.file_path)

    try:
        content = file_bytes.read().decode("utf-8")
    except UnicodeDecodeError:
        await message.reply("❌ Plik musi być zapisany w UTF-8")
        return

    # parsowanie linii
    values = [
        line.strip()
        for line in content.splitlines()
        if line.strip()
    ]

    if not values:
        await message.reply("❌ Plik nie zawiera żadnych danych")
        return

    # BATCH INSERT (optymalne)
    await StockRepository.add_mass_stock(
        product_id=product_id,
        values=values
    )

    await state.clear()

    await message.reply(
        f"✅ Dodano <b>{len(values)}</b> stocków do produktu ID <b>{product_id}</b>",
        parse_mode="HTML"
    )


@router.message(Command("help"))
async def admin_help(message: Message):
    if message.from_user.id not in BotConfig.admin_ids():
        return

    text = (
        "🛠 <b>Panel administratora — dostępne komendy</b>\n\n"

        "📁 <b>Kategorie</b>\n"
        "• <code>/delete_category &lt;id&gt;</code>\n"
        "  Usuwa kategorię oraz wszystkie przypisane do niej produkty i stock.\n\n"

        "📦 <b>Produkty</b>\n"
        "• <code>/delete_product &lt;id&gt;</code>\n"
        "  Usuwa produkt oraz cały jego stock.\n\n"

        "📦 <b>Stock</b>\n"
        "• <code>/delete_stock &lt;id&gt;</code>\n"
        "  Usuwa pojedynczy wpis stocku.\n\n"

        "• <code>/add_mass_stock &lt;id_produktu&gt;</code>\n"
        "  Masowe dodawanie stocku z pliku .txt (1 linia = 1 stock).\n\n"

        "🖼 <b>Wygląd bota</b>\n"
        "• <code>/set_photo</code>\n"
        "  Ustawia zdjęcie menu głównego (bot poprosi o wysłanie zdjęcia).\n\n"

        "💰 <b>Saldo użytkownika</b>\n"
        "• <code>/update_balance &lt;user_id&gt; &lt;kwota&gt;</code>\n"
        "  Zwiększa lub zmniejsza saldo użytkownika.\n"
        "  Kwota może być dodatnia lub ujemna.\n"
        "  Przykład:\n"
        "  <code>/update_balance 123456789 10</code>\n"
        "  <code>/update_balance 123456789 -5</code>\n\n"

        "🔄 <b>Konfiguracja</b>\n"
        "• <code>/reload</code>\n"
        "  Przeładowuje konfigurację bota z bazy danych.\n\n"

        "ℹ️ <b>Pomoc</b>\n"
        "• <code>/help</code>\n"
        "  Wyświetla listę komend administracyjnych.\n"
        "\n\nID kategorii/produktu/stocku znajdziesz w admin menu w sekcji <b>Przeglądaj</b>"
    )

    await message.answer(text, parse_mode="HTML")
