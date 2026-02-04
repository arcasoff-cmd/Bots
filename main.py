import asyncio
from aiogram import Bot, Dispatcher
from config import TOKEN
from database import init_db
from handlers import routers
from bot_runner import run_all_bots


async def main():
    await init_db()

    bot = Bot(token=TOKEN)
    dp = Dispatcher()

    for r in routers:
        dp.include_router(r)

    # Запуск дочерних ботов в отдельной задаче
    asyncio.create_task(run_all_bots())

    print("🚀 Bot Constructor started!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())