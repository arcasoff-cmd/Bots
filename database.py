import aiosqlite
from config import DB_PATH


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript('''
            CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY, username TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS bots(
                id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER, token TEXT UNIQUE,
                name TEXT, username TEXT, welcome_msg TEXT, status INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS commands(
                id INTEGER PRIMARY KEY AUTOINCREMENT, bot_id INTEGER, cmd TEXT,
                response TEXT, media_type TEXT, media_id TEXT);
            CREATE TABLE IF NOT EXISTS autoreply(
                id INTEGER PRIMARY KEY AUTOINCREMENT, bot_id INTEGER, trigger TEXT,
                response TEXT, media_type TEXT, media_id TEXT, exact_match INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS buttons(
                id INTEGER PRIMARY KEY AUTOINCREMENT, bot_id INTEGER, name TEXT,
                btn_type TEXT, content TEXT, url TEXT, parent_id INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS bot_users(
                id INTEGER PRIMARY KEY AUTOINCREMENT, bot_id INTEGER, user_id INTEGER,
                username TEXT, ref_by INTEGER, clicks INTEGER DEFAULT 0,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, UNIQUE(bot_id, user_id));
            CREATE TABLE IF NOT EXISTS stats(
                id INTEGER PRIMARY KEY AUTOINCREMENT, bot_id INTEGER, event TEXT,
                count INTEGER DEFAULT 1, date TEXT);
            CREATE TABLE IF NOT EXISTS logs(
                id INTEGER PRIMARY KEY AUTOINCREMENT, bot_id INTEGER, user_id INTEGER,
                action TEXT, data TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
        ''')
        await db.commit()


class DB:
    @staticmethod
    async def execute(sql, params=()):
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(sql, params)
            await db.commit()

    @staticmethod
    async def fetchone(sql, params=()):
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(sql, params) as c:
                return await c.fetchone()

    @staticmethod
    async def fetchall(sql, params=()):
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(sql, params) as c:
                return await c.fetchall()

    @staticmethod
    async def insert(sql, params=()):
        async with aiosqlite.connect(DB_PATH) as db:
            c = await db.execute(sql, params)
            await db.commit()
            return c.lastrowid