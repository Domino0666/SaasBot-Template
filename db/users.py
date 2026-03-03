from db.database import Database
from models.user import User
from typing import Optional
from uuid import UUID
from config import BOT_ID


class UsersRepository:

    @staticmethod
    async def create_table():
        await Database.execute("""
        CREATE TABLE IF NOT EXISTS users (
            tg_id BIGINT NOT NULL,
            bot_id UUID NOT NULL,
            balance NUMERIC(10,2) DEFAULT 0,
            created_at TIMESTAMP DEFAULT NOW(),
            PRIMARY KEY (tg_id, bot_id)
        )
        """)

    @staticmethod
    async def add_user(tg_id: int, bot_id: UUID = BOT_ID):
        await Database.execute(
            """
            INSERT INTO users (tg_id, bot_id)
            VALUES ($1, $2)
            ON CONFLICT (tg_id, bot_id) DO NOTHING
            """,
            tg_id, bot_id
        )

    @staticmethod
    async def get_user(tg_id: int, bot_id: UUID = BOT_ID) -> Optional[User]:
        row = await Database.fetchone(
            "SELECT tg_id, bot_id, balance FROM users WHERE tg_id=$1 AND bot_id=$2",
            tg_id, bot_id
        )
        return User(**row) if row else None

    @staticmethod
    async def update_balance(tg_id: int, amount: float, bot_id: UUID = BOT_ID):
        await Database.execute(
            """
            UPDATE users
            SET balance = balance + $1
            WHERE tg_id=$2 AND bot_id=$3
            """,
            amount, tg_id, bot_id
        )
