from typing import Any
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.methods import TelegramMethod
from aiogram.exceptions import TelegramBadRequest, TelegramNotFound
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
import logging

logger = logging.getLogger(__name__)

from database.models import User, Task, Note
from config import settings

router = Router()

PERIOD_TABS = {
    "day": "День",
    "week": "Неделя",
    "month": "Месяц",
    "year": "Год"
}

# Прямые методы Bot API 10.3 для работы с Rich Messages
class SendRichMessage(TelegramMethod[dict[str, Any]]):
    __returning__ = dict[str, Any]
    __api_method__ = "sendRichMessage"

    chat_id: int | str
    rich_message: dict[str, Any]

class EditMessageRichMessage(TelegramMethod[dict[str, Any]]):
    __returning__ = dict[str, Any]
    __api_method__ = "editMessageText"

    chat_id: int | str
    message_id: int
    text: str = "План"
    rich_message: dict[str, Any]

def spacer_block() -> dict[str, Any]:
    """Невидимый блок-разделитель для создания аккуратного отступа от кнопок."""
    return {"type": "paragraph", "text": "\u200B"}

def build_rich_message_payload(tasks: list[Task], period: str, notice: str = "") -> dict[str, Any]:
    """Собирает карточку Rich Message со всеми кнопками внутри и отступами."""
    blocks: list[dict[str, Any]] = []

    # 1. Заголовок периода
    header = f"📅 План: {PERIOD_TABS[period]}"
    if notice:
        header += f"  |  {notice}"

    blocks.append({
        "type": "heading",
        "size": 3,
        "text": header
    })

    # 2. Вкладки периодов (День / Неделя / Месяц / Год)
    tab_buttons = []
    for p_key, p_name in PERIOD_TABS.items():
        is_current = (p_key == period)
        btn: dict[str, Any] = {
            "text": f"• {p_name} •" if is_current else p_name,
            "callback_data": f"tab:{p_key}"
        }
        if is_current:
            btn["style"] = "primary"
            btn["disabled"] = {}
        tab_buttons.append(btn)

    blocks.append({
        "type": "buttons",
        "buttons": tab_buttons
    })

    # Отступ между верхними вкладками и списком задач
    blocks.append(spacer_block())

    # 3. Список задач и кнопки отметки выполнения
    if not tasks:
        blocks.append({
            "type": "paragraph",
            "text": "Задач пока нет. Напишите любую задачу прямо в чат."
        })
    else:
        for idx, t in enumerate(tasks, start=1):
            icon = "✅" if t.is_done else "⬜"
            blocks.append({
                "type": "paragraph",
                "text": f"{icon} {idx}. {t.title}"
            })

        # Отступ между текстом задач и цифровыми кнопками
        blocks.append(spacer_block())

        task_buttons = []
        for idx, t in enumerate(tasks, start=1):
            t_btn: dict[str, Any] = {
                "text": f"✅ {idx}" if t.is_done else f"⬜ {idx}",
                "callback_data": f"toggle:{t.id}:{period}"
            }
            if t.is_done:
                t_btn["style"] = "success"
            task_buttons.append(t_btn)

        # Группируем цифровые кнопки рядами по 5 штук
        for i in range(0, len(task_buttons), 5):
            blocks.append({
                "type": "buttons",
                "buttons": task_buttons[i:i + 5]
            })

    # Отступ перед подсказкой
    blocks.append(spacer_block())

    # 4. Подсказка с копируемыми в один клик символами (#, @, ?)
    hint_text = "💡 Быстрый ввод: текст — День | # — Неделя | @ — Месяц | ? — Заметка \n\nmade by antbled"
    blocks.append({
        "type": "paragraph",
        "text": hint_text,
        "entities": [
            {"type": "code", "offset": hint_text.index("#"), "length": 1},
            {"type": "code", "offset": hint_text.index("@"), "length": 1},
            {"type": "code", "offset": hint_text.index("?"), "length": 1},
        ]
    })

    # Отступ перед нижней панелью кнопок внутри сообщения
    blocks.append(spacer_block())

    # 5. Нижняя панель действий и навигации внутри пузыря
    if any(t.is_done for t in tasks):
        blocks.append({
            "type": "buttons",
            "buttons": [
                {
                    "text": "🧹 Очистить выполненные",
                    "callback_data": f"clear_done:{period}",
                    "style": "danger"
                }
            ]
        })

    blocks.append({
        "type": "buttons",
        "buttons": [
            {"text": "📝 Заметки", "callback_data": "notes_menu"},
            {"text": "⚙️ Опции", "callback_data": "settings_menu"},
            {"text": "💎 PRO", "callback_data": "buy_pro"},
        ]
    })

    return {"blocks": blocks}

async def render_planner_screen(
    bot: Bot,
    chat_id: int,
    user: User,
    session: AsyncSession,
    period: str = "day",
    notice: str = ""
):
    tasks = (await session.scalars(
        select(Task)
        .where(Task.user_id == user.id, Task.period_type == period)
        .order_by(Task.is_done, Task.id)
    )).all()

    rich_payload = build_rich_message_payload(tasks, period, notice)

    if user.menu_msg_id:
        try:
            await bot(EditMessageRichMessage(
                chat_id=chat_id,
                message_id=user.menu_msg_id,
                rich_message=rich_payload,
            ))
            return
        except (TelegramBadRequest, TelegramNotFound) as e:
            # Если текст и кнопки не изменились (например, повторный тап), просто выходим
            if "message is not modified" in str(e).lower():
                return

    res = await bot(SendRichMessage(
        chat_id=chat_id,
        rich_message=rich_payload,
    ))
    user.menu_msg_id = res["message_id"]
    await session.commit()

@router.callback_query(F.data.startswith("tab:"))
async def switch_tab(callback: CallbackQuery, session: AsyncSession, bot: Bot):
    period = callback.data.split(":")[1]
    user = await session.scalar(select(User).where(User.tg_id == callback.from_user.id))

    if period == "year" and not user.is_premium:
        await callback.answer("🔒 Планирование на год доступно в PRO-версии!", show_alert=True)
        return

    await render_planner_screen(bot, callback.message.chat.id, user, session, period=period)
    await callback.answer()

@router.callback_query(F.data.startswith("toggle:"))
async def toggle_task(callback: CallbackQuery, session: AsyncSession, bot: Bot):
    try:
        _, task_id_str, period = callback.data.split(":")
        task_id = int(task_id_str)
    except (ValueError, IndexError):
        logger.warning("Некорректные callback-данные toggle: %s", callback.data)
        await callback.answer("Ошибка: некорректные данные.", show_alert=True)
        return

    user = await session.scalar(select(User).where(User.tg_id == callback.from_user.id))
    task = await session.scalar(
        select(Task).where(Task.id == task_id, Task.user_id == user.id)
    )

    if not task:
        await callback.answer("Задача не найдена.", show_alert=True)
        return

    task.is_done = not task.is_done
    await session.commit()

    await render_planner_screen(bot, callback.message.chat.id, user, session, period=period)
    await callback.answer()

@router.callback_query(F.data.startswith("clear_done:"))
async def clear_done_tasks(callback: CallbackQuery, session: AsyncSession, bot: Bot):
    period = callback.data.split(":")[1]
    user = await session.scalar(select(User).where(User.tg_id == callback.from_user.id))

    await session.execute(
        delete(Task).where(
            Task.user_id == user.id,
            Task.period_type == period,
            Task.is_done == True
        )
    )
    await session.commit()

    await render_planner_screen(
        bot, callback.message.chat.id, user, session, period=period, notice="Выполненные очищены"
    )
    await callback.answer("🧹 Готово")

@router.message(F.text & ~F.text.startswith("/"))
async def quick_input_handler(message: Message, session: AsyncSession, bot: Bot):
    user = await session.scalar(select(User).where(User.tg_id == message.from_user.id))
    if not user:
        user = User(tg_id=message.from_user.id)
        session.add(user)
        await session.commit()

    raw_text = message.text.strip()

    try:
        await message.delete()
    except TelegramBadRequest:
        pass

    if raw_text.startswith("?"):
        content = raw_text[1:].strip()
        if content:
            session.add(Note(user_id=user.id, content=content))
            await session.commit()
            await render_planner_screen(
                bot, message.chat.id, user, session, period="day", notice="Заметка сохранена 📝"
            )
        return

    period = "day"
    if raw_text.startswith("#"):
        period = "week"
        title = raw_text[1:].strip()
    elif raw_text.startswith("@"):
        period = "month"
        title = raw_text[1:].strip()
    else:
        title = raw_text.lstrip("!").strip()

    if not title:
        return

    if not user.is_premium:
        active_tasks = (await session.scalars(
            select(Task).where(
                Task.user_id == user.id,
                Task.period_type == period,
                Task.is_done == False
            )
        )).all()
        if len(active_tasks) >= settings.FREE_MAX_TASKS_PER_PERIOD:
            await render_planner_screen(
                bot, message.chat.id, user, session, period=period,
                notice=f"Лимит {settings.FREE_MAX_TASKS_PER_PERIOD} задач (нужен PRO)"
            )
            return

    session.add(Task(user_id=user.id, period_type=period, title=title))
    await session.commit()
    await render_planner_screen(bot, message.chat.id, user, session, period=period, notice="Добавлено ✅")
