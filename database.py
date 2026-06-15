import aiosqlite

DB_PATH = "dictionary.db"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS words (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                word TEXT NOT NULL COLLATE NOCASE UNIQUE,
                author_name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()


async def add_word(word: str, author_name: str) -> bool:
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO words (word, author_name) VALUES (?, ?)",
                (word.strip(), author_name)
            )
            await db.commit()
            return True
    except aiosqlite.IntegrityError:
        return False


async def get_word(word: str) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM words WHERE word = ? COLLATE NOCASE",
            (word.strip(),)
        ) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None


async def search_words(query: str) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM words WHERE word LIKE ? ORDER BY word LIMIT 20",
            (f"%{query}%",)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]


async def get_all_words(offset: int = 0, limit: int = 10) -> tuple[list[dict], int]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT COUNT(*) FROM words") as cursor:
            total = (await cursor.fetchone())[0]
        async with db.execute(
            "SELECT * FROM words ORDER BY word LIMIT ? OFFSET ?",
            (limit, offset)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows], total


async def delete_word(word: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "DELETE FROM words WHERE word = ? COLLATE NOCASE",
            (word.strip(),)
        )
        await db.commit()
        return cursor.rowcount > 0


async def get_random_word() -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM words ORDER BY RANDOM() LIMIT 1") as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None


async def get_stats() -> tuple[int, list[dict]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT COUNT(*) FROM words") as cursor:
            total = (await cursor.fetchone())[0]
        async with db.execute(
            """SELECT author_name, COUNT(*) as cnt
               FROM words
               GROUP BY author_name
               ORDER BY cnt DESC
               LIMIT 10"""
        ) as cursor:
            rows = await cursor.fetchall()
            top = [{"author_name": r["author_name"], "count": r["cnt"]} for r in rows]
            return total, top
