from db.database import Database
from models.order import PurchaseHistory
from uuid import UUID
from config import BOT_ID


class PurchaseHistoryRepository:

    @staticmethod
    async def create_table():
        await Database.execute("""
        CREATE TABLE IF NOT EXISTS purchase_history (
            id SERIAL PRIMARY KEY,
            user_id BIGINT NOT NULL,
            product_id INT NOT NULL,
            product_name TEXT NOT NULL,
            price NUMERIC(10,2) NOT NULL,
            stock_value TEXT,
            created_at TIMESTAMP DEFAULT NOW(),
            bot_id UUID NOT NULL
        )
        """)

    @staticmethod
    async def add_purchase(user_id: int, product_id: int, product_name: str,
                           price: float, stock_value: float, bot_id: UUID = BOT_ID):
        await Database.execute(
            """
            INSERT INTO purchase_history
            (user_id, product_id, product_name, price, stock_value, bot_id)
            VALUES ($1, $2, $3, $4, $5, $6)
            """,
            user_id, product_id, product_name, price, stock_value, bot_id
        )

    @staticmethod
    async def count_by_user(user_id: int, bot_id: UUID = BOT_ID) -> int:
        row = await Database.fetchone(
            "SELECT COUNT(*) AS count FROM purchase_history WHERE user_id=$1 AND bot_id=$2",
            user_id, bot_id
        )
        return row["count"]

    @staticmethod
    async def get_by_user_paginated(user_id: int, limit: int, offset: int, bot_id: UUID = BOT_ID):
        rows = await Database.fetchall(
            """
            SELECT id, user_id, product_id, product_name, price, stock_value, created_at
            FROM purchase_history
            WHERE user_id=$1 AND bot_id=$2
            ORDER BY id DESC
            LIMIT $3 OFFSET $4
            """,
            user_id, bot_id, limit, offset
        )

        return [
            PurchaseHistory(
                id=row["id"],
                user_id=row["user_id"],
                product_id=row["product_id"],
                product_name=row["product_name"],
                price=float(row["price"]),
                stock_value=row["stock_value"] if row["stock_value"] else None,
                created_at=row["created_at"],
                bot_id=bot_id
            )
            for row in rows
        ]

    @staticmethod
    async def get_by_id(purchase_id: int, bot_id: UUID = BOT_ID):
        row = await Database.fetchone(
            """
            SELECT id, user_id, product_id, product_name, price, stock_value, created_at
            FROM purchase_history
            WHERE id=$1 AND bot_id=$2
            """,
            purchase_id, bot_id
        )

        if not row:
            return None

        return PurchaseHistory(
            id=row["id"],
            user_id=row["user_id"],
            product_id=row["product_id"],
            product_name=row["product_name"],
            price=float(row["price"]),
            stock_value=row["stock_value"] if row["stock_value"] else None,
            created_at=row["created_at"],
            bot_id=bot_id
        )
