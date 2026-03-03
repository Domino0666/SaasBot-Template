from db.database import Database
from models.category import Category
from uuid import UUID
from config import BOT_ID  # <- domyślne BOT_ID

class CategoryRepository:

    @staticmethod
    async def create_table():
        await Database.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            bot_id UUID NOT NULL
        )
        """)

    @staticmethod
    async def add_category(name: str, bot_id: UUID = BOT_ID):
        await Database.execute(
            "INSERT INTO categories (name, bot_id) VALUES ($1, $2)",
            name, bot_id
        )

    @staticmethod
    async def get_all(bot_id: UUID = BOT_ID):
        rows = await Database.fetchall(
            "SELECT id, name FROM categories WHERE bot_id=$1 ORDER BY id",
            bot_id
        )
        return [Category(id=row["id"], name=row["name"], bot_id=bot_id) for row in rows]

    @staticmethod
    async def get_by_id(category_id: int, bot_id: UUID = BOT_ID):
        row = await Database.fetchone(
            "SELECT id, name FROM categories WHERE id=$1 AND bot_id=$2",
            category_id, bot_id
        )
        return Category(id=row["id"], name=row["name"], bot_id=bot_id) if row else None

    @staticmethod
    async def delete(category_id: int, bot_id: UUID = BOT_ID):
        await Database.execute(
            "DELETE FROM categories WHERE id=$1 AND bot_id=$2",
            category_id, bot_id
        )
