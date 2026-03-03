from aiogram import Router
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup


from services.botConfig import BotConfig

router = Router()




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
class ShopStates(StatesGroup):
    choosing_category = State()
    choosing_product = State()

# --- KEYBOARDS ---
async def categories_keyboard(categories_repo) -> InlineKeyboardMarkup:
    categories = await categories_repo.get_all()
    buttons = [[InlineKeyboardButton(text=cat.name, callback_data=f"shop:category:{cat.id}")] for cat in categories]
    buttons.append([InlineKeyboardButton(text="🔙 Cofnij", callback_data="shop:back_to_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

async def products_keyboard(products_repo, category_id: int) -> InlineKeyboardMarkup:
    products = await products_repo.get_by_category(category_id)
    buttons = [[InlineKeyboardButton(text=f"{p.name} - {p.price} PLN", callback_data=f"shop:product:{p.id}")] for p in products]
    buttons.append([InlineKeyboardButton(text="🔙 Cofnij", callback_data="shop:back_to_categories")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def product_action_keyboard(product_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="💳 Kup", callback_data=f"shop:buy:{product_id}"),
                InlineKeyboardButton(text="❌ Zamknij", callback_data=f"shop:close:{product_id}")
            ],
            [
                InlineKeyboardButton(text="🔙 Cofnij", callback_data="shop:back_to_products")
            ]
        ]
    )

# --- CALLBACK HANDLERS ---
@router.callback_query(lambda c: c.data == "menu:shop")
async def shop_menu(call: CallbackQuery, state: FSMContext, **kwargs):
    categories_repo = kwargs["categories_repo"]
    kb = await categories_keyboard(categories_repo)
    await call.message.edit_caption(caption="🛒 Wybierz kategorię:", reply_markup=kb)
    await state.set_state(ShopStates.choosing_category)
    await call.answer()


@router.callback_query(lambda c: c.data.startswith("shop:category:") or c.data == "shop:back_to_menu")
async def choose_category(call: CallbackQuery, state: FSMContext, **kwargs):
    if call.data == "shop:back_to_menu":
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
        return

    category_id = int(call.data.split(":")[-1])
    await state.update_data(category_id=category_id)
    products_repo = kwargs["products_repo"]
    kb = await products_keyboard(products_repo, category_id)

    await call.message.edit_caption(caption="📦 Wybierz produkt:", reply_markup=kb)
    await state.set_state(ShopStates.choosing_product)
    await call.answer()


@router.callback_query(lambda c: c.data.startswith("shop:product:") or c.data in ["shop:back_to_categories", "shop:back_to_products"])
async def choose_product(call: CallbackQuery, state: FSMContext, **kwargs):
    data = await state.get_data()
    category_id = data.get("category_id")
    products_repo = kwargs["products_repo"]

    # Cofnięcie z produktu do listy produktów
    if call.data == "shop:back_to_products":
        if category_id is None:
            await call.answer()
            return
        kb = await products_keyboard(products_repo, category_id)
        await call.message.edit_caption(caption="📦 Wybierz produkt:", reply_markup=kb)
        await state.set_state(ShopStates.choosing_product)
        await call.answer()
        return

    # Cofnięcie z produktu do kategorii
    if call.data == "shop:back_to_categories":
        categories_repo = kwargs["categories_repo"]
        kb = await categories_keyboard(categories_repo)
        await call.message.edit_caption(caption="🛒 Wybierz kategorię:", reply_markup=kb)
        await state.set_state(ShopStates.choosing_category)
        await call.answer()
        return

    # Normalne wybranie produktu
    product_id = int(call.data.split(":")[-1])
    product = await products_repo.get_by_id(product_id)
    if not product:
        await call.answer("❌ Produkt nie istnieje", show_alert=True)
        return

    kb = product_action_keyboard(product_id)
    await call.message.answer_photo(
        photo=product.image_id,
        caption=f"📦 {product.name}\n\n{product.description}\n💰 Cena: {product.price} PLN",
        reply_markup=kb
    )
    await call.answer()


# --- OBSŁUGA KUP / ZAMKNIJ ---
@router.callback_query(lambda c: c.data.startswith("shop:buy:"))
async def buy_product(call: CallbackQuery, state: FSMContext, **kwargs):
    user_id = call.from_user.id
    product_id = int(call.data.split(":")[-1])

    products_repo = kwargs["products_repo"]
    stock_repo = kwargs["stock_repo"]
    users_repo = kwargs["users_repo"]

    product = await products_repo.get_by_id(product_id)
    if not product:
        await call.answer("❌ Produkt nie istnieje", show_alert=True)
        return

    stock_item = await stock_repo.get_unused_stock(product_id)
    if not stock_item:
        await call.answer("❌ Produkt chwilowo niedostępny", show_alert=True)
        return

    user = await users_repo.get_user(user_id)
    if not user:
        await call.answer("❌ Nie znaleziono użytkownika", show_alert=True)
        return

    if user.balance < product.price:
        await call.answer("❌ Nie masz wystarczająco środków", show_alert=True)
        return

    await users_repo.update_balance(user_id, -product.price)
    await stock_repo.mark_as_used(stock_item.id)

    await call.message.answer(f"✅ Zakupiono {product.name}!\n Twoje konto: {stock_item.value}\n\nZnajdziesz je również w sekcji zamówienia")
    orders_repo = kwargs["orders_repo"]

    await orders_repo.add_purchase(
        user_id=user_id,
        product_id=product.id,
        product_name=product.name,
        price=product.price,
        stock_value=stock_item.value
    )

    await call.answer()


@router.callback_query(lambda c: c.data.startswith("shop:close:"))
async def close_product_message(call: CallbackQuery):
    await call.message.delete()
    await call.answer()
