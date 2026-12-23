import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

import config
import db
import seed
from handlers import admin, quiz, user

async def main():
    logging.basicConfig(level=logging.INFO)
    if not config.BOT_TOKEN:
        raise SystemExit("Не задан BOT_TOKEN в файле .env")

    db.init_db()
    db.sync_admins(config.ADMIN_IDS)
    added = seed.seed_if_empty()
    if added:
        logging.info("Добавлено начальных вопросов: %s", added)

    bot = Bot(config.BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(admin.router)
    dp.include_router(user.router)
    dp.include_router(quiz.router)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())