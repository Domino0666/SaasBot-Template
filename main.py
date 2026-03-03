import asyncio
from aiogram import Bot, Dispatcher

import config
from config import BOT_TOKEN

from db.database import Database
from db.users import UsersRepository
from db.payments import PaymentsRepository
from db.products import ProductRepository
from db.stock import StockRepository
from db.categories import CategoryRepository
from db.orders import PurchaseHistoryRepository
from db.bot_cert import BotCertRepository

from handlers.start import router as start_router
from handlers.dev import router as dev_router
from handlers.wallet import router as wallet_router
from handlers.shop import router as shop_router
from handlers.admin import router as admin_router
from handlers.orders import router as orders_router
from handlers.admin_commands import router as admin_commands_router

from services.payments import PaymentsService

from sys import exit as CloseProgram

from services.botConfig import BotConfig

async def main():

    # --- CHECK CERT ---



    cert = await BotCertRepository.check_cert(config.BOT_TOKEN)
    if cert.bot_cert:
        print("Certyfikat zgodny")
    else:
        print("Certyfikat wygasł")
        CloseProgram()

    await BotConfig.load(bot_id=config.BOT_ID)


    # --- BOT ---
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    # --- DATABASE ---
    await Database.init_pool()

    # --- REPO ---
    users_repo = UsersRepository()
    # payments_repo = PaymentsRepository()
    # payments_service = PaymentsService(payments_repo)
    categories_repo = CategoryRepository()
    products_repo = ProductRepository()
    stock_repo = StockRepository()
    orders_repo = PurchaseHistoryRepository()

    # --- DEPENDENCJE W DISPATCHERZE ---
    dp["users_repo"] = users_repo
    # dp["payments_repo"] = payments_repo
    dp["categories_repo"] = categories_repo
    dp["products_repo"] = products_repo
    dp["stock_repo"] = stock_repo
    dp["orders_repo"] = orders_repo
    # dp["payments_service"] = payments_service

    # --- ROUTERY ---
    dp.include_router(start_router)
    dp.include_router(dev_router)
    dp.include_router(wallet_router)
    dp.include_router(shop_router)
    dp.include_router(admin_router)
    dp.include_router(orders_router)
    dp.include_router(admin_commands_router)

    try:
        print("🤖 Bot uruchomiony")
        await dp.start_polling(bot)
    finally:
        await Database.close_pool()
        print("🛑 Baza danych zamknięta")


if __name__ == "__main__":
    asyncio.run(main())
