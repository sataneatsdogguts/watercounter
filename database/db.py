import aiosqlite

DB_PATH = "watercounter.db"

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                telegram_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.commit()

async def get_user_status(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT status FROM users WHERE telegram_id = ?",
            (telegram_id,)
        ) as cursor:
            result = await cursor.fetchone()

    return result[0] if result else None

async def add_user(telegram_id: int, username: str, first_name: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT OR IGNORE INTO users
            (telegram_id, username, first_name, status)
            VALUES (?, ?, ?, 'pending')
        """, (telegram_id, username, first_name))

        await db.commit()

async def update_user_status(telegram_id: int, status: str):
    if status not in ("approved", "rejected"):
        raise ValueError("Недопустимый статус")

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET status = ? WHERE telegram_id = ?",
            (status, telegram_id)
        )

        await db.commit()

async def get_user(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("""
            SELECT telegram_id, username, first_name, status
            FROM users
            WHERE telegram_id = ?
        """, (telegram_id,)) as cursor:
            result = await cursor.fetchone()

    return result
