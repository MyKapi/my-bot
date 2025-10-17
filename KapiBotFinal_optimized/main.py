# main.py
import logging
import sys
import asyncio
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import TOKEN
from database import init_db
from handlers import admin, categories, start, common
from middlewares.subscription_check import SubscriptionCheckMiddleware, router as sub_router

async def main():
    if not TOKEN or not str(TOKEN).strip():
        raise RuntimeError("BOT_TOKEN пустой: проверь переменную окружения BOT_TOKEN или значение в config.py")
    storage = MemoryStorage()
    bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=storage)

    dp.message.middleware(SubscriptionCheckMiddleware())
    dp.callback_query.middleware(SubscriptionCheckMiddleware())

    dp.include_router(sub_router)
    dp.include_router(start.router)
    dp.include_router(admin.router)
    dp.include_router(categories.router)
    dp.include_router(common.router)

    await init_db()
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("Stopped.")
