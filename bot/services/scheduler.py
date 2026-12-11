import logging
from datetime import datetime, timezone, timedelta
from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from database.engine import session_maker
from database.models import User, Task

logger = logging.getLogger(__name__)

# Символы, которые нужно экранировать в Telegram Markdown
_MARKDOWN_SPECIAL = r"_*[]()~\`>#+-=|{}.!"


def escape_markdown(text: str) -> str:
    """Экранировать спецсимволы Markdown в пользовательском контенте."""
    for ch in _MARKDOWN_SPECIAL:
        text = text.replace(ch, "\\" + ch)
    return text


async def send_daily_digests(bot: Bot):
    """Запускается каждый час в :00 минут и рассылает сводки по часовым пясям."""
    now_utc = datetime.now(timezone.utc)

    async with session_maker() as session:
        users = (await session.scalars(select(User).where(User.notifications_on == True))).all()

        for user in users:
            user_time = now_utc + timedelta(hours=user.tz_offset)

            # Утренняя сводка в 09:00
            if user_time.hour == 9:
                tasks = (await session.scalars(
                    select(Task).where(Task.user_id == user.id, Task.period_type == "day", Task.is_done == False)
                )).all()

                if tasks:
                    task_lines = "\n".join(f"\u2022 {escape_markdown(t.title)}" for t in tasks)
                    text = f"\u2600\ufe0f **\u0414оброе утро! \u041fлан на сегодня:**\n\n{task_lines}"
                else:
                    text = "\u2600\ufe0f **\u0414оброе утро!** \u041dа \u0441егодня \u0437адач показ нет. \u041dапишите \u0438х прямо в чат!"

                try:
                    await bot.send_message(user.tg_id, text, parse_mode="Markdown")
                except Exception as e:
                    logger.exception("\u041dе удалось отправить утренний дайджест пользователю %s: %s", user.tg_id, e)

            # Вечерний итог в 21:00
            elif user_time.hour == 21:
                tasks = (await session.scalars(
                    select(Task).where(Task.user_id == user.id, Task.period_type == "day")
                )).all()

                if tasks:
                    done_count = sum(1 for t in tasks if t.is_done)
                    undone = [t.title for t in tasks if not t.is_done]
                    text = f"\ud83c\udf3a **\u0418тоги дня:** \u0432ыполнено {done_count} \u0438з {len(tasks)}.\n"
                    if undone:
                        text += "\n\u041eстало\u0441\u044c:\n" + "\n".join(f"\u2b1c {escape_markdown(title)}" for title in undone)
                    try:
                        await bot.send_message(user.tg_id, text, parse_mode="Markdown")
                    except Exception as e:
                        logger.exception("\u041dе удалось отправить вечерний дайджест пользователю %s: %s", user.tg_id, e)


def setup_scheduler(bot: Bot) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()
    # \u0417апуск каждый час ровно в 00 минут
    scheduler.add_job(send_daily_digests, "cron", minute=0, args=[bot])
    return scheduler
