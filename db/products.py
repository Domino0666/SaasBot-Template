from db.database import Database
from models.product import Product
from uuid import UUID
from config import BOT_ID


class ProductRepository:

    @staticmethod
    async def create_table():
        await Database.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id SERIAL PRIMARY KEY,
            category_id INT NOT NULL REFERENCES categories(id),
            name TEXT NOT NULL,
            price NUMERIC(10,2) NOT NULL,
            description TEXT,
            image_id TEXT,
            bot_id UUID NOT NULL
        )
        """)

    @staticmethod
    async def add_product(category_id: int, name: str, price: float,
                          description: str, image_url: str, bot_id: UUID = BOT_ID):
        await Database.execute(
            """
            INSERT INTO products (category_id, name, price, description, image_id, bot_id)
            VALUES ($1, $2, $3, $4, $5, $6)
            """,
            category_id, name, price, description, image_url, bot_id
        )

    @staticmethod
    async def get_by_category(category_id: int, bot_id: UUID = BOT_ID):
        rows = await Database.fetchall(
            """
            SELECT id, category_id, name, price, description, image_id
            FROM products
            WHERE category_id=$1 AND bot_id=$2
            ORDER BY id
            """,
            category_id, bot_id
        )

        return [
            Product(
                id=row["id"],
                category_id=row["category_id"],
                name=row["name"],
                price=float(row["price"]),
                description=row["description"],
                image_id=row["image_id"],
                bot_id=bot_id
            )
            for row in rows
        ]

    @staticmethod
    async def get_by_id(product_id: int, bot_id: UUID = BOT_ID):
        row = await Database.fetchone(
            """
            SELECT id, category_id, name, price, description, image_id
            FROM products
            WHERE id=$1 AND bot_id=$2
            """,
            product_id, bot_id
        )

        if not row:
            return None

        return Product(
            id=row["id"],
            category_id=row["category_id"],
            name=row["name"],
            price=float(row["price"]),
            description=row["description"],
            image_id=row["image_id"],
            bot_id=bot_id
        )

    @staticmethod
    async def delete(product_id: int, bot_id: UUID = BOT_ID):
        await Database.execute(
            "DELETE FROM products WHERE id=$1 AND bot_id=$2",
            product_id, bot_id
        )

    @staticmethod
    async def get_by_category_ids(category_id: int, bot_id: UUID = BOT_ID):
        rows = await Database.fetchall(
            "SELECT id FROM products WHERE category_id=$1 AND bot_id=$2",
            category_id, bot_id
        )
        return [row["id"] for row in rows]
