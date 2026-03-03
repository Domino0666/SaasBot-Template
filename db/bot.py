
from db.database import Database

from typing import Optional, List

class BotRepository:

    @staticmethod
    async def update_menu_image_by_bot_id(bot_id: str, file_id: str):
        pool = await Database.init_pool()
        async with pool.acquire() as conn:
            await conn.execute(
                "UPDATE bots SET menu_image_id=$1 WHERE bot_id=$2",
                file_id, bot_id
            )

    @staticmethod
    async def get_image_id(bot_id: str) -> str:
        pool = await Database.init_pool()
        async with pool.acquire() as conn:
            record = await conn.fetchrow(
                "SELECT menu_image_id FROM bots WHERE bot_id=$1",
                bot_id
            )
            return record["menu_image_id"] if record else None

    @staticmethod
    async def get_admin_ids(bot_id: str) -> List[int]:
        pool = await Database.init_pool()
        async with pool.acquire() as conn:
            records = await conn.fetch(
                "SELECT admin_id FROM bot_admins WHERE bot_id=$1",
                bot_id
            )
            return [row["admin_id"] for row in records]

    @staticmethod
    async def get_nowpayments_api_key(bot_id: str) -> Optional[str]:

        pool = await Database.init_pool()
        async with pool.acquire() as conn:
            record = await conn.fetchrow(
                "SELECT nowpayments_api_key FROM bots WHERE bot_id=$1",
                bot_id
            )
            return record["nowpayments_api_key"] if record else None

    @staticmethod
    async def get_bot_name(bot_id: str) -> Optional[str]:

        pool = await Database.init_pool()
        async with pool.acquire() as conn:
            record = await conn.fetchrow(
                "SELECT bot_name FROM bots WHERE bot_id=$1",
                bot_id
            )
            return record["bot_name"] if record else None


    @staticmethod
    async def is_first_start(bot_id: str) -> Optional[bool]:

        pool = await Database.init_pool()
        async with pool.acquire() as conn:
            record = await conn.fetchrow(
                "SELECT is_first_start FROM bots WHERE bot_id=$1",
                bot_id
            )
            return record["is_first_start"] if record else None

    @staticmethod
    async def change_first_start(bot_id: str) -> None:

        pool = await Database.init_pool()
        async with pool.acquire() as conn:
            await conn.fetchrow(
                "UPDATE bots SET is_first_start = FALSE WHERE bot_id =$1",
                bot_id

            )
