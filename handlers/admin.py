from aiogram import Router
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import StateFilter

from db.categories import CategoryRepository
from db.products import ProductRepository
from db.stock import StockRepository

from services.botConfig import BotConfig

router = Router()


# --- STATES ---
class AdminStates(StatesGroup):
    choosing_action = State()
    entering_category_name = State()
    choosing_category_for_product = State()
    entering_product_data = State()  # name;price;description;image_url
    choosing_category_for_stock = State()
    choosing_product_for_stock = State()
    entering_stock_value = State()

    browsing_categories = State()
    browsing_products = State()
    browsing_stock = State()


# --- KEYBOARDS ---
def admin_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Dodaj kategorię", callback_data="admin:add_category")],
            [InlineKeyboardButton(text="➕ Dodaj produkt", callback_data="admin:add_product")],
            [InlineKeyboardButton(text="➕ Dodaj stock", callback_data="admin:add_stock")],
            [InlineKeyboardButton(text="📂 Przeglądaj", callback_data="admin:browse")],
        ]
    )



def cancel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Cofnij", callback_data="admin:cancel")]
        ]
    )


async def categories_keyboard(categories_repo: CategoryRepository) -> InlineKeyboardMarkup:
    categories = await categories_repo.get_all()
    buttons = [
        [InlineKeyboardButton(text=cat.name, callback_data=f"admin:category:{cat.id}")]
        for cat in categories
    ]
    buttons.append([InlineKeyboardButton(text="🔙 Cofnij", callback_data="admin:back_to_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


async def products_keyboard(products_repo: ProductRepository, category_id: int) -> InlineKeyboardMarkup:
    products = await products_repo.get_by_category(category_id)
    buttons = [
        [InlineKeyboardButton(text=p.name, callback_data=f"admin:product:{p.id}")]
        for p in products
    ]
    buttons.append([InlineKeyboardButton(text="🔙 Cofnij", callback_data="admin:back_to_categories")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# --- HELPERS ---
def is_admin(user_id: int) -> bool:
    return user_id in BotConfig.admin_ids()


# --- PANEL ADMINA ---
@router.callback_query(lambda c: c.data == "admin:menu")
async def admin_panel(call: CallbackQuery, state: FSMContext, **kwargs):
    if not is_admin(call.from_user.id):
        await call.answer("❌ Brak uprawnień", show_alert=True)
        return

    kb = admin_menu_keyboard()
    await call.message.edit_caption(caption="⚙️ Panel administratora:", reply_markup=kb)
    await state.set_state(AdminStates.choosing_action)
    await call.answer()


# --- WYBÓR AKCJI W PANELU ---
@router.callback_query(StateFilter(AdminStates.choosing_action))
async def admin_menu(call: CallbackQuery, state: FSMContext, **kwargs):
    if not is_admin(call.from_user.id):
        await call.answer("❌ Brak uprawnień", show_alert=True)
        return

    categories_repo: CategoryRepository = kwargs["categories_repo"]
    await state.clear()  # reset poprzednich danych FSM

    if call.data == "admin:add_category":
        await call.message.edit_caption(caption="📝 Wpisz nazwę nowej kategorii:", reply_markup=cancel_keyboard())
        await state.set_state(AdminStates.entering_category_name)

    elif call.data == "admin:add_product":
        kb = await categories_keyboard(categories_repo)
        await call.message.edit_caption(caption="📂 Wybierz kategorię dla nowego produktu:", reply_markup=kb)
        await state.set_state(AdminStates.choosing_category_for_product)

    elif call.data == "admin:add_stock":
        kb = await categories_keyboard(categories_repo)
        await call.message.edit_caption(caption="📂 Wybierz kategorię, aby dodać stock do produktów:", reply_markup=kb)
        await state.set_state(AdminStates.choosing_category_for_stock)

    await call.answer()


# --- ANULOWANIE WSZELKICH AKCJI ---
@router.callback_query(lambda c: c.data == "admin:cancel")
async def cancel_action(call: CallbackQuery, state: FSMContext):
    await state.clear()
    kb = admin_menu_keyboard()
    await call.message.edit_caption(caption="⚙️ Panel administratora:", reply_markup=kb)
    await state.set_state(AdminStates.choosing_action)
    await call.answer("❌ Akcja anulowana")


# --- DODAWANIE KATEGORII ---
@router.message(AdminStates.entering_category_name)
async def add_category(message: Message, state: FSMContext, **kwargs):
    data = await state.get_data()
    # jeśli akcja została anulowana
    if not data.get("active", True):
        return

    categories_repo: CategoryRepository = kwargs["categories_repo"]
    await categories_repo.add_category(message.text)
    await message.answer(f"✅ Kategoria '{message.text}' dodana.")
    await state.set_state(AdminStates.choosing_action)


# --- DODAWANIE PRODUKTÓW ---
@router.callback_query(StateFilter(AdminStates.choosing_category_for_product))
async def choose_category_for_product(call: CallbackQuery, state: FSMContext, **kwargs):
    if call.data == "admin:back_to_menu":
        kb = admin_menu_keyboard()
        await call.message.edit_caption(caption="⚙️ Panel administratora:", reply_markup=kb)
        await state.set_state(AdminStates.choosing_action)
        await call.answer()
        return

    category_id = int(call.data.split(":")[-1])
    await state.update_data(category_id=category_id)
    await call.message.edit_caption(
        caption="📝 Wpisz dane produktu w formacie:\n`nazwa; cena; opis; image_id`\nImage ID zdobędziesz wpisując komende /fileid",
        reply_markup=cancel_keyboard()
    )
    await state.set_state(AdminStates.entering_product_data)
    await call.answer()


@router.message(AdminStates.entering_product_data)
async def add_product(message: Message, state: FSMContext, **kwargs):
    data = await state.get_data()
    if not data.get("active", True):
        return

    category_id = data["category_id"]
    products_repo: ProductRepository = kwargs["products_repo"]

    try:
        name, price, description, image_url = message.text.split(";")
        price = float(price.strip())
    except Exception:
        await message.answer("❌ Błąd formatu danych. Użyj: nazwa; cena; opis; image_url")
        return

    await products_repo.add_product(category_id, name.strip(), price, description.strip(), image_url.strip())
    await message.answer(f"✅ Produkt '{name.strip()}' dodany.")
    await state.set_state(AdminStates.choosing_action)


# --- DODAWANIE STOCKU ---
@router.callback_query(StateFilter(AdminStates.choosing_category_for_stock))
async def choose_category_for_stock(call: CallbackQuery, state: FSMContext, **kwargs):
    if call.data == "admin:back_to_menu":
        kb = admin_menu_keyboard()
        await call.message.edit_caption(caption="⚙️ Panel administratora:", reply_markup=kb)
        await state.set_state(AdminStates.choosing_action)
        await call.answer()
        return

    category_id = int(call.data.split(":")[-1])
    await state.update_data(category_id=category_id)

    products_repo: ProductRepository = kwargs["products_repo"]
    kb = await products_keyboard(products_repo, category_id)
    await call.message.edit_caption(caption="📦 Wybierz produkt, aby dodać stock:", reply_markup=kb)
    await state.set_state(AdminStates.choosing_product_for_stock)
    await call.answer()


@router.callback_query(StateFilter(AdminStates.choosing_product_for_stock))
async def choose_product_for_stock(call: CallbackQuery, state: FSMContext, **kwargs):
    if call.data == "admin:back_to_categories":
        kb = await categories_keyboard(kwargs["categories_repo"])
        await call.message.edit_caption(caption="📂 Wybierz kategorię, aby dodać stock do produktów:", reply_markup=kb)
        await state.set_state(AdminStates.choosing_category_for_stock)
        await call.answer()
        return

    product_id = int(call.data.split(":")[-1])
    await state.update_data(product_id=product_id)
    await call.message.edit_caption(caption="📝 Wprowadź dane produktu ( czyli to co otrzyma użytkownik po za kupie ):", reply_markup=cancel_keyboard())
    await state.set_state(AdminStates.entering_stock_value)
    await call.answer()


@router.message(AdminStates.entering_stock_value)
async def add_stock(message: Message, state: FSMContext, **kwargs):
    data = await state.get_data()
    if not data.get("active", True):
        return

    product_id = data["product_id"]
    stock_repo: StockRepository = kwargs["stock_repo"]

    await stock_repo.add_stock(product_id, message.text)
    await message.answer(f"✅ Dodano stock: {message.text}")
    await state.set_state(AdminStates.choosing_action)



@router.callback_query(lambda c: c.data == "admin:browse")
async def browse_categories(call: CallbackQuery, state: FSMContext, **kwargs):
    categories_repo: CategoryRepository = kwargs["categories_repo"]
    categories = await categories_repo.get_all()

    buttons = [
        [InlineKeyboardButton(
            text=f"[ID: {cat.id}] {cat.name}",
            callback_data=f"browse:category:{cat.id}"
        )]
        for cat in categories
    ]

    buttons.append([InlineKeyboardButton(text="🔙 Cofnij", callback_data="admin:menu")])

    await call.message.edit_caption(
        caption="📂 Kategorie:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await state.set_state(AdminStates.browsing_categories)
    await call.answer()



@router.callback_query(StateFilter(AdminStates.browsing_categories))
async def browse_products(call: CallbackQuery, state: FSMContext, **kwargs):
    category_id = int(call.data.split(":")[-1])

    products_repo: ProductRepository = kwargs["products_repo"]
    products = await products_repo.get_by_category(category_id)

    buttons = [
        [InlineKeyboardButton(
            text=f"[ID: {p.id}] {p.name}",
            callback_data=f"browse:product:{p.id}"
        )]
        for p in products
    ]

    buttons.append([InlineKeyboardButton(text="🔙 Cofnij", callback_data="admin:browse")])

    await call.message.edit_caption(
        caption=f"📦 Produkty (kategoria ID: {category_id}):",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await state.set_state(AdminStates.browsing_products)
    await state.update_data(category_id=category_id)
    await call.answer()


@router.callback_query(StateFilter(AdminStates.browsing_products))
async def browse_stock(call: CallbackQuery, state: FSMContext, **kwargs):
    product_id = int(call.data.split(":")[-1])

    stock_repo: StockRepository = kwargs["stock_repo"]

    rows = await stock_repo.get_by_product(product_id)

    if not rows:
        await call.answer("Brak stocku dla tego produktu", show_alert=True)
        return

    buttons = [
        [
            InlineKeyboardButton(
                text=f"[ID: {row['id']}] {row['value']} | {'USED' if row['used'] else 'UNUSED'}",
                callback_data="noop"
            )
        ]
        for row in rows
    ]

    buttons.append([
        InlineKeyboardButton(
            text="🔙 Cofnij",
            callback_data="browse:back_to_products"
        )
    ])

    await call.message.edit_caption(
        caption=f"📄 Stock (produkt ID: {product_id}):",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )

    await state.set_state(AdminStates.browsing_stock)
    await call.answer()



@router.callback_query(lambda c: c.data == "browse:back_to_products")
async def back_to_products(call: CallbackQuery, state: FSMContext, **kwargs):
    data = await state.get_data()
    category_id = data["category_id"]

    products_repo: ProductRepository = kwargs["products_repo"]
    products = await products_repo.get_by_category(category_id)

    buttons = [
        [InlineKeyboardButton(
            text=f"[ID: {p.id}] {p.name}",
            callback_data=f"browse:product:{p.id}"
        )]
        for p in products
    ]

    buttons.append([InlineKeyboardButton(text="🔙 Cofnij", callback_data="admin:browse")])

    await call.message.edit_caption(
        caption=f"📦 Produkty (kategoria ID: {category_id}):",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await state.set_state(AdminStates.browsing_products)
    await call.answer()
