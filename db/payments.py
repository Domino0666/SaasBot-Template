# /db/payments.py
from typing import Optional, List
from db.database import Database
import asyncpg

from models.payment import Payment

class PaymentsRepository:

    @staticmethod
    async def create_table():
        pool = await Database.init_pool()
        async with pool.acquire() as conn:
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS payments (
                    id BIGSERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    bot_id UUID NOT NULL,
                    amount_fiat FLOAT NOT NULL,
                    crypto_coin TEXT NOT NULL,
                    payment_id UUID NOT NULL,
                    status TEXT NOT NULL,
                    CONSTRAINT unique_user_payment UNIQUE (user_id, payment_id)
                );
            """)

    @staticmethod
    async def create_payment(user_id: int, bot_id: str, amount: float, crypto_coin: str, payment_id: str, status: str):
        pool = await Database.init_pool()
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO payments (user_id, bot_id, amount_fiat, crypto_coin, payment_id, status)
                VALUES ($1, $2, $3, $4, $5, $6)
                ON CONFLICT (user_id, payment_id) DO NOTHING
                """,
                user_id, bot_id, amount, crypto_coin, payment_id, status
            )

    @staticmethod
    async def get_payment(payment_id: str) -> Optional[Payment]:
        pool = await Database.init_pool()
        async with pool.acquire() as conn:
            record = await conn.fetchrow(
                "SELECT * FROM payments WHERE payment_id=$1",
                payment_id
            )
            if record:
                return Payment(
                    user_id=record["user_id"],
                    bot_id=str(record["bot_id"]),
                    amount=record["amount_fiat"],
                    crypto_coin=record["crypto_coin"],
                    payment_id=str(record["payment_id"]),
                    status=record["status"]
                )
            return None

    @staticmethod
    async def update_status(payment_id: str, status: str):
        pool = await Database.init_pool()
        async with pool.acquire() as conn:
            await conn.execute(
                "UPDATE payments SET status=$1 WHERE payment_id=$2",
                status, payment_id
            )

    @staticmethod
    async def get_all_payments_for_user(user_id: int) -> List[Payment]:
        pool = await Database.init_pool()
        async with pool.acquire() as conn:
            records = await conn.fetch(
                "SELECT * FROM payments WHERE user_id=$1",
                user_id
            )
            return [
                Payment(
                    user_id=r["user_id"],
                    bot_id=str(r["bot_id"]),
                    amount=r["amount_fiat"],
                    crypto_coin=r["crypto_coin"],
                    payment_id=str(r["payment_id"]),
                    status=r["status"]
                ) for r in records
            ]
