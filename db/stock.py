from db.database import Database
from models.stock import ProductStock
from uuid import UUID
from config import BOT_ID


class StockRepository:

    @staticmethod
    async def create_table():
        await Database.execute("""
        CREATE TABLE IF NOT EXISTS stock (
            id SERIAL PRIMARY KEY,
            product_id INT NOT NULL REFERENCES products(id),
            value TEXT NOT NULL,
            used BOOLEAN DEFAULT FALSE,
            bot_id UUID NOT NULL
        )
        """)

    @staticmethod
    async def add_stock(product_id: int, value: str, bot_id: UUID = BOT_ID):
        await Database.execute(
            "INSERT INTO stock (product_id, value, bot_id) VALUES ($1, $2, $3)",
            product_id, value, bot_id
        )

    @staticmethod
    async def get_unused_stock(product_id: int, bot_id: UUID = BOT_ID):
        row = await Database.fetchone(
            """
            SELECT id, product_id, value, used
            FROM stock
            WHERE product_id=$1 AND bot_id=$2 AND used=FALSE
            ORDER BY id
            LIMIT 1
            """,
            product_id, bot_id
        )

        if not row:
            return None

        return ProductStock(
            id=row["id"],
            product_id=row["product_id"],
            value=row["value"],
            used=row["used"],
            bot_id=bot_id
        )

    @staticmethod
    async def mark_as_used(stock_id: int, bot_id: UUID = BOT_ID):
        await Database.execute(
            "UPDATE stock SET used=TRUE WHERE id=$1 AND bot_id=$2",
            stock_id, bot_id
        )

    @staticmethod
    async def delete_by_product(product_id: int, bot_id: UUID = BOT_ID):
        await Database.execute(
            "DELETE FROM stock WHERE product_id=$1 AND bot_id=$2",
            product_id, bot_id
        )

    @staticmethod
    async def get_by_status(used: bool, limit: int, offset: int, bot_id: UUID = BOT_ID):
        rows = await Database.fetchall(
            """
            SELECT id, product_id, value, used
            FROM stock
            WHERE used=$1 AND bot_id=$2
            LIMIT $3 OFFSET $4
            """,
            used, bot_id, limit, offset
        )

        return [
            ProductStock(
                id=row["id"],
                product_id=row["product_id"],
                value=row["value"],
                used=row["used"],
                bot_id=bot_id
            )
            for row in rows
        ]

    @staticmethod
    async def count_by_status(used: bool, bot_id: UUID = BOT_ID) -> int:
        row = await Database.fetchone(
            "SELECT COUNT(*) AS c FROM stock WHERE used=$1 AND bot_id=$2",
            used, bot_id
        )
        return row["c"] if row else 0

    @staticmethod
    async def delete(stock_id: int, bot_id: UUID = BOT_ID):
        await Database.execute(
            "DELETE FROM stock WHERE id=$1 AND bot_id=$2",
            stock_id, bot_id
        )

    @staticmethod
    async def get_by_product(product_id: int, bot_id: UUID = BOT_ID):
        rows = await Database.fetchall(
            """
            SELECT id, value, used
            FROM stock
            WHERE product_id=$1 AND bot_id=$2
            ORDER BY id
            """,
            product_id, bot_id
        )
        return rows


    # @staticmethod
    # async def add_mass_stock(product_id: int, values: list[str], bot_id: UUID = BOT_ID):
    #     if not values:
    #         return
    #
    #     query_values = []
    #     placeholders = []
    #
    #     for i, val in enumerate(values):
    #         idx = i * 3
    #         placeholders.append(f"($${idx+1}$$, $${idx+2}$$, $${idx+3}$$)")
    #         query_values.extend([product_id, val, bot_id])
    #
    #     query = f"INSERT INTO stock (product_id, value, bot_id) VALUES " + ",".join(placeholders)
    #
    #     await Database.execute(query, *query_values)

    @staticmethod
    async def add_mass_stock(
            product_id: int,
            values: list[str],
            bot_id: UUID = BOT_ID
    ):
        if not values:
            return

        records = [
            (product_id, value, bot_id)
            for value in values
        ]

        await Database.executemany(
            "INSERT INTO stock (product_id, value, bot_id) VALUES ($1, $2, $3)",
            records
        )

