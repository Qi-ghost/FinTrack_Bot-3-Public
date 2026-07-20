import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

import config
from access import AccessMiddleware
import handlers_commands
import handlers_entry


async def main():
    logging.basicConfig(level=logging.INFO)

    if not config.BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN не задан. Проверьте .env / переменные окружения.")
    if not config.GOOGLE_SHEET_ID:
        raise RuntimeError("GOOGLE_SHEET_ID не задан. Проверьте .env / переменные окружения.")

    bot = Bot(token=config.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())

    dp.message.middleware(AccessMiddleware())
    dp.callback_query.middleware(AccessMiddleware())

    dp.include_router(handlers_commands.router)
    dp.include_router(handlers_entry.router)

    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("FinTrack bot запущен, начинаю polling…")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
