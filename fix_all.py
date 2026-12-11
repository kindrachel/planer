# -*- coding: utf-8 -*-
import io

# Fix models.py - replace literal backslash-n with real newlines
path_models = 'c:/Users/Acer neAspair/Desktop/planer/database/models.py'
with io.open(path_models, 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace(
    'mapped_column(\\n        DateTime, default=lambda: datetime.now(timezone.utc)\\n    )',
    'mapped_column(\n        DateTime, default=lambda: datetime.now(timezone.utc)\n    )'
)

with io.open(path_models, 'w', encoding='utf-8') as f:
    f.write(content)
print('models.py: OK')

# Fix scheduler.py - write fresh with UTF-8 and proper Cyrillic
path_sched = 'c:/Users/Acer neAspair/Desktop/planer/bot/services/scheduler.py'
scheduler_code = u'''import logging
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
    """\u042d\u043a\u0440\u0430\u043d\u0438\u0440\u043e\u0432\u0430\u0442\u044c \u0441\u043f\u0435\u0446\u0441\u0438\u043c\u0432\u043e\u043b\u044b Markdown \u0432 \u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u0441\u043a\u043e\u043c \u043a\u043e\u043d\u0442\u0435\u043d\u0442\u0435."""
    for ch in _MARKDOWN_SPECIAL:
        text = text.replace(ch, "\\\\" + ch)
    return text


async def send_daily_digests(bot: Bot):
    """\u0417\u0430\u043f\u0443\u0441\u043a\u0430\u0435\u0442\u0441\u044f \u043a\u0430\u0436\u0434\u044b\u0439 \u0447\u0430\u0441 \u0432 :00 \u043c\u0438\u043d\u0443\u0442 \u0438 \u0440\u0430\u0441\u0441\u044b\u043b\u0430\u0435\u0442 \u0441\u0432\u043e\u0434\u043a\u0438 \u043f\u043e \u0447\u0430\u0441\u043e\u0432\u044b\u043c \u043f\u044f\u0441\u044f\u043c."""
    now_utc = datetime.now(timezone.utc)

    async with session_maker() as session:
        users = (await session.scalars(select(User).where(User.notifications_on == True))).all()

        for user in users:
            user_time = now_utc + timedelta(hours=user.tz_offset)

            # \u0423\u0442\u0440\u0435\u043d\u043d\u044f\u044f \u0441\u0432\u043e\u0434\u043a\u0430 \u0432 09:00
            if user_time.hour == 9:
                tasks = (await session.scalars(
                    select(Task).where(Task.user_id == user.id, Task.period_type == "day", Task.is_done == False)
                )).all()

                if tasks:
                    task_lines = "\\n".join(f"\\u2022 {escape_markdown(t.title)}" for t in tasks)
                    text = f"\\u2600\\ufe0f **\\u0414\u043e\u0431\u0440\u043e\u0435 \u0443\u0442\u0440\u043e! \\u041f\u043b\u0430\u043d \u043d\u0430 \u0441\u0435\u0433\u043e\u0434\u043d\u044f:**\\n\\n{task_lines}"
                else:
                    text = "\\u2600\\ufe0f **\\u0414\u043e\u0431\u0440\u043e\u0435 \u0443\u0442\u0440\u043e!** \\u041d\u0430 \\u0441\u0435\u0433\u043e\u0434\u043d\u044f \\u0437\u0430\u0434\u0430\u0447 \u043f\u043e\u043a\u0430\u0437 \u043d\u0435\u0442. \\u041d\u0430\u043f\u0438\u0448\u0438\u0442\u0435 \\u0438\u0445 \u043f\u0440\u044f\u043c\u043e \u0432 \u0447\u0430\u0442!"

                try:
                    await bot.send_message(user.tg_id, text, parse_mode="Markdown")
                except Exception as e:
                    logger.exception("\\u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u043e\u0442\u043f\u0440\u0430\u0432\u0438\u0442\u044c \u0443\u0442\u0440\u0435\u043d\u043d\u0438\u0439 \u0434\u0430\u0439\u0434\u0436\u0435\u0441\u0442 \u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044e %s: %s", user.tg_id, e)

            # \u0412\u0435\u0447\u0435\u0440\u043d\u0438\u0439 \u0438\u0442\u043e\u0433 \u0432 21:00
            elif user_time.hour == 21:
                tasks = (await session.scalars(
                    select(Task).where(Task.user_id == user.id, Task.period_type == "day")
                )).all()

                if tasks:
                    done_count = sum(1 for t in tasks if t.is_done)
                    undone = [t.title for t in tasks if not t.is_done]
                    text = f"\\ud83c\\udf3a **\\u0418\u0442\u043e\u0433\u0438 \u0434\u043d\u044f:** \\u0432\u044b\u043f\u043e\u043b\u043d\u0435\u043d\u043e {done_count} \\u0438\u0437 {len(tasks)}.\\n"
                    if undone:
                        text += "\\n\\u041e\u0441\u0442\u0430\u043b\u043e\\u0441\\u044c:\\n" + "\\n".join(f"\\u2b1c {escape_markdown(title)}" for title in undone)
                    try:
                        await bot.send_message(user.tg_id, text, parse_mode="Markdown")
                    except Exception as e:
                        logger.exception("\\u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u043e\u0442\u043f\u0440\u0430\u0432\u0438\u0442\u044c \u0432\u0435\u0447\u0435\u0440\u043d\u0438\u0439 \u0434\u0430\u0439\u0434\u0436\u0435\u0441\u0442 \u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044e %s: %s", user.tg_id, e)


def setup_scheduler(bot: Bot) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()
    # \\u0417\u0430\u043f\u0443\u0441\u043a \u043a\u0430\u0436\u0434\u044b\u0439 \u0447\u0430\u0441 \u0440\u043e\u0432\u043d\u043e \u0432 00 \u043c\u0438\u043d\u0443\u0442
    scheduler.add_job(send_daily_digests, "cron", minute=0, args=[bot])
    return scheduler
'''

with io.open(path_sched, 'w', encoding='utf-8') as f:
    f.write(scheduler_code)
print('scheduler.py: OK')