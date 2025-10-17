# database.py
from __future__ import annotations
import aiosqlite

DB_PATH = "softwares.db"

async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as conn:
        await conn.execute("PRAGMA journal_mode=WAL;")
        await conn.execute("PRAGMA synchronous=NORMAL;")
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS softwares (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                source_chat_id INTEGER,
                source_message_id INTEGER,
                category TEXT,
                custom_id TEXT
            )
        ''')
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_softwares_category ON softwares(category)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_softwares_name ON softwares(name)")
        await conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_softwares_custom ON softwares(custom_id)")
        await conn.commit()

async def execute_query(query: str, params: tuple = ()):
    async with aiosqlite.connect(DB_PATH) as conn:
        cursor = await conn.execute(query, params)
        await conn.commit()
        return cursor

async def fetch_query(query: str, params: tuple = ()):
    async with aiosqlite.connect(DB_PATH) as conn:
        async with conn.execute(query, params) as cursor:
            return await cursor.fetchall()

async def fetch_one(query: str, params: tuple = ()):
    async with aiosqlite.connect(DB_PATH) as conn:
        async with conn.execute(query, params) as cursor:
            return await cursor.fetchone()

async def fetch_val(query: str, params: tuple = ()):
    row = await fetch_one(query, params)
    return row[0] if row else None
