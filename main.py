import asyncio
import logging
import os
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message
from aiogram.client.session.aiohttp import AiohttpSession
from sqlalchemy import select

from database.engine import engine, session_maker
from database.models import Base, User
from bot.handlers import tasks, notes, settings as settings_handler
from bot.handlers.tasks import render_planner_screen
from bot.services.scheduler import setup_scheduler

# Загружаем переменные из файла .env в окружение системы
load_dotenv()


class DbSessionMiddleware:
    async def __call__(self, handler, event, data):
        async with session_maker() as session:
            data["session"] = session
            return await handler(event, data)


async def cmd_start(message: Message, session, bot: Bot):
    user = await session.scalar(select(User).where(User.tg_id == message.from_user.id))
    if not user:
        user = User(tg_id=message.from_user.id)
        session.add(user)
        await session.commit()

    # Сбрасываем старый ID окна, чтобы /start открыл свежий экран внизу чата
    user.menu_msg_id = None
    await session.commit()

    try:
        await message.delete()
    except Exception:
        pass

    await render_planner_screen(bot, message.chat.id, user, session, period="day")


async def main():
    logging.basicConfig(level=logging.INFO)

    token = os.getenv("BOT_TOKEN")
    if not token:
        raise ValueError("Ошибка: переменная BOT_TOKEN не найдена в файле .env")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Проверяем наличие PROXY_URL в .env (если не указан — работаем напрямую)
    proxy_url = os.getenv("PROXY_URL")
    session = AiohttpSession(proxy=proxy_url) if proxy_url else None

    bot = Bot(token=token, session=session)
    dp = Dispatcher()

    dp.update.outer_middleware(DbSessionMiddleware())

    dp.message.register(cmd_start, CommandStart())
    dp.include_router(notes.router)
    dp.include_router(settings_handler.router)
    # Роутер tasks подключаем последним, так как он перехватывает весь обычный текст
    dp.include_router(tasks.router)

    scheduler = setup_scheduler(bot)
    scheduler.start()

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
