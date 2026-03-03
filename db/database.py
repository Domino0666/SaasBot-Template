# db/database.py
import asyncpg
from typing import Optional, Sequence
from config import DATABASE

class Database:
    _pool: Optional[asyncpg.Pool] = None

    @classmethod
    async def init_pool(cls):
        if cls._pool is None:
            cls._pool = await asyncpg.create_pool(DATABASE)
        return cls._pool

    @classmethod
    async def close_pool(cls):
        if cls._pool:
            await cls._pool.close()
            cls._pool = None

    @classmethod
    async def execute(cls, query: str, *params):
        pool = await cls.init_pool()
        async with pool.acquire() as conn:
            return await conn.execute(query, *params)

    @classmethod
    async def fetchone(cls, query: str, *params):
        pool = await cls.init_pool()
        async with pool.acquire() as conn:
            return await conn.fetchrow(query, *params)

    @classmethod
    async def fetchall(cls, query: str, *params):
        pool = await cls.init_pool()
        async with pool.acquire() as conn:
            return await conn.fetch(query, *params)

    @classmethod
    async def executemany(cls, query: str, records: Sequence[Sequence]):

        pool = await cls.init_pool()
        async with pool.acquire() as conn:
            async with conn.transaction():  # transakcja, żeby było atomiczne
                await conn.executemany(query, records)