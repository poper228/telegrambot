from __future__ import annotations

import aiosqlite
from config import DB_PATH


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id         INTEGER PRIMARY KEY,
                username        TEXT,
                first_name      TEXT NOT NULL,
                city            TEXT,
                search_count    INTEGER NOT NULL DEFAULT 0,
                created_at      TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS stickers_have (
                user_id         INTEGER NOT NULL,
                sticker_number  INTEGER NOT NULL,
                quantity        INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY (user_id, sticker_number),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            );

            CREATE TABLE IF NOT EXISTS stickers_need (
                user_id         INTEGER NOT NULL,
                sticker_number  INTEGER NOT NULL,
                PRIMARY KEY (user_id, sticker_number),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            );

            CREATE TABLE IF NOT EXISTS ads (
                ad_id       INTEGER PRIMARY KEY AUTOINCREMENT,
                text        TEXT NOT NULL,
                button_text TEXT,
                button_url  TEXT,
                active      INTEGER NOT NULL DEFAULT 1,
                created_at  TEXT DEFAULT (datetime('now'))
            );
        """)
        await db.commit()


async def upsert_user(user_id: int, username: str | None, first_name: str, city: str | None = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO users (user_id, username, first_name, city)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username   = excluded.username,
                first_name = excluded.first_name,
                city       = COALESCE(excluded.city, city)
        """, (user_id, username, first_name, city))
        await db.commit()


async def set_user_city(user_id: int, city: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET city = ? WHERE user_id = ?", (city, user_id))
        await db.commit()


async def get_user(user_id: int) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None


async def increment_search_count(user_id: int) -> int:
    """Increment and return the new search count."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET search_count = search_count + 1 WHERE user_id = ?", (user_id,)
        )
        await db.commit()
        async with db.execute(
            "SELECT search_count FROM users WHERE user_id = ?", (user_id,)
        ) as cur:
            row = await cur.fetchone()
            return row[0] if row else 0


# --- stickers HAVE ---

async def add_stickers_have(user_id: int, numbers: list[int]):
    async with aiosqlite.connect(DB_PATH) as db:
        for n in numbers:
            await db.execute("""
                INSERT INTO stickers_have (user_id, sticker_number, quantity)
                VALUES (?, ?, 1)
                ON CONFLICT(user_id, sticker_number) DO UPDATE SET
                    quantity = quantity + 1
            """, (user_id, n))
        await db.commit()


async def remove_stickers_have(user_id: int, numbers: list[int]):
    async with aiosqlite.connect(DB_PATH) as db:
        for n in numbers:
            await db.execute("""
                UPDATE stickers_have SET quantity = quantity - 1
                WHERE user_id = ? AND sticker_number = ?
            """, (user_id, n))
        await db.execute(
            "DELETE FROM stickers_have WHERE user_id = ? AND quantity <= 0", (user_id,)
        )
        await db.commit()


async def clear_stickers_have(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM stickers_have WHERE user_id = ?", (user_id,))
        await db.commit()


async def get_stickers_have(user_id: int) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT sticker_number, quantity FROM stickers_have WHERE user_id = ? ORDER BY sticker_number",
            (user_id,)
        ) as cur:
            return [dict(r) for r in await cur.fetchall()]


# --- stickers NEED ---

async def add_stickers_need(user_id: int, numbers: list[int]):
    async with aiosqlite.connect(DB_PATH) as db:
        for n in numbers:
            await db.execute(
                "INSERT OR IGNORE INTO stickers_need (user_id, sticker_number) VALUES (?, ?)",
                (user_id, n)
            )
        await db.commit()


async def remove_stickers_need(user_id: int, numbers: list[int]):
    async with aiosqlite.connect(DB_PATH) as db:
        for n in numbers:
            await db.execute(
                "DELETE FROM stickers_need WHERE user_id = ? AND sticker_number = ?",
                (user_id, n)
            )
        await db.commit()


async def clear_stickers_need(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM stickers_need WHERE user_id = ?", (user_id,))
        await db.commit()


async def get_stickers_need(user_id: int) -> list[int]:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT sticker_number FROM stickers_need WHERE user_id = ? ORDER BY sticker_number",
            (user_id,)
        ) as cur:
            return [r[0] for r in await cur.fetchall()]


# --- matching ---

async def find_matches(user_id: int, offset: int = 0, limit: int = 5) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT
                u.user_id,
                u.username,
                u.first_name,
                u.city,
                GROUP_CONCAT(DISTINCT sh.sticker_number) AS they_have_i_need,
                GROUP_CONCAT(DISTINCT sn.sticker_number) AS they_need_i_have
            FROM users u
            JOIN stickers_have sh ON sh.user_id = u.user_id
            JOIN stickers_need my_need ON my_need.sticker_number = sh.sticker_number AND my_need.user_id = ?
            JOIN stickers_need sn ON sn.user_id = u.user_id
            JOIN stickers_have my_have ON my_have.sticker_number = sn.sticker_number AND my_have.user_id = ?
            WHERE u.user_id != ?
            GROUP BY u.user_id
            ORDER BY
                COUNT(DISTINCT sh.sticker_number) + COUNT(DISTINCT sn.sticker_number) DESC
            LIMIT ? OFFSET ?
        """, (user_id, user_id, user_id, limit, offset)) as cur:
            return [dict(r) for r in await cur.fetchall()]


async def count_matches(user_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("""
            SELECT COUNT(DISTINCT u.user_id)
            FROM users u
            JOIN stickers_have sh ON sh.user_id = u.user_id
            JOIN stickers_need my_need ON my_need.sticker_number = sh.sticker_number AND my_need.user_id = ?
            JOIN stickers_need sn ON sn.user_id = u.user_id
            JOIN stickers_have my_have ON my_have.sticker_number = sn.sticker_number AND my_have.user_id = ?
            WHERE u.user_id != ?
        """, (user_id, user_id, user_id)) as cur:
            row = await cur.fetchone()
            return row[0] if row else 0


async def get_stats() -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM users") as cur:
            users = (await cur.fetchone())[0]
        async with db.execute("SELECT COUNT(DISTINCT user_id) FROM stickers_have") as cur:
            active_traders = (await cur.fetchone())[0]
        return {"users": users, "active_traders": active_traders}


# --- ads ---

async def create_ad(text: str, button_text: str | None, button_url: str | None) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO ads (text, button_text, button_url) VALUES (?, ?, ?)",
            (text, button_text, button_url),
        )
        await db.commit()
        return cur.lastrowid


async def get_active_ads() -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM ads WHERE active = 1 ORDER BY ad_id") as cur:
            return [dict(r) for r in await cur.fetchall()]


async def get_all_ads() -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM ads ORDER BY ad_id DESC") as cur:
            return [dict(r) for r in await cur.fetchall()]


async def toggle_ad(ad_id: int, active: bool):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE ads SET active = ? WHERE ad_id = ?", (int(active), ad_id))
        await db.commit()


async def delete_ad(ad_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM ads WHERE ad_id = ?", (ad_id,))
        await db.commit()


async def get_random_active_ad() -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM ads WHERE active = 1 ORDER BY RANDOM() LIMIT 1"
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None
