from typing import Any
from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery
from aiogram.exceptions import TelegramBadRequest, TelegramNotFound
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import logging

logger = logging.getLogger(__name__)

from database.models import User
from bot.handlers.tasks import EditMessageRichMessage, SendRichMessage, spacer_block

router = Router()

TIMEZONES = {
    "Калининград (+2)": 2,
    "Москва (+3)": 3,
    "Самара (+4)": 4,
    "Екатеринбург (+5)": 5,
    "Омск (+6)": 6,
    "Красноярск (+7)": 7,
    "Иркутск (+8)": 8,
    "Владивосток (+10)": 10
}

def build_settings_rich_payload(user: User) -> dict[str, Any]:
    """Собирает карточку настроек Rich Message с кнопками внутри и отступами."""
    blocks: list[dict[str, Any]] = []

    # 1. Заголовок
    blocks.append({
        "type": "heading",
        "size": 3,
        "text": "⚙️ Настройки планера"
    })

    blocks.append(spacer_block())

    # 2. Текущий статус настроек
    notif_status = "🔔 Вкл (09:00 и 21:00)" if user.notifications_on else "🔕 Выкл"
    blocks.append({
        "type": "paragraph",
        "text": f"🌍 Часовой пояс: UTC+{user.tz_offset}\n📬 Дайджесты: {notif_status}"
    })

    blocks.append(spacer_block())

    blocks.append({
        "type": "paragraph",
        "text": "Выберите ваш часовой пояс:"
    })

    # 3. Кнопки выбора часового пояса (по 2 в ряд, активный подсвечен)
    tz_items = list(TIMEZONES.items())
    for i in range(0, len(tz_items), 2):
        row_buttons = []
        for city, offset in tz_items[i:i + 2]:
            is_current = (user.tz_offset == offset)
            btn: dict[str, Any] = {
                "text": f"✅ {city}" if is_current else city,
                "callback_data": f"set_tz:{offset}"
            }
            if is_current:
                btn["style"] = "primary"
                btn["disabled"] = {}
            row_buttons.append(btn)

        blocks.append({
            "type": "buttons",
            "buttons": row_buttons
        })

    blocks.append(spacer_block())

    # 4. Кнопка переключения уведомлений и возврата в планер
    toggle_label = "🔕 Выключить дайджесты" if user.notifications_on else "🔔 Включить дайджесты"
    blocks.append({
        "type": "buttons",
        "buttons": [
            {
                "text": toggle_label,
                "callback_data": "toggle_notif",
                "style": "danger" if user.notifications_on else "success"
            }
        ]
    })

    blocks.append({
        "type": "buttons",
        "buttons": [
            {
                "text": "↩ В планер",
                "callback_data": "tab:day"
            }
        ]
    })

    return {"blocks": blocks}

async def render_settings_screen(bot: Bot, chat_id: int, user: User, session: AsyncSession):
    """Отрисовывает или обновляет экран настроек в едином окне."""
    rich_payload = build_settings_rich_payload(user)

    if user.menu_msg_id:
        try:
            await bot(EditMessageRichMessage(
                chat_id=chat_id,
                message_id=user.menu_msg_id,
                text="Настройки",
                rich_message=rich_payload,
            ))
            return
        except (TelegramBadRequest, TelegramNotFound) as e:
            if "message is not modified" in str(e).lower():
                return

    res = await bot(SendRichMessage(
        chat_id=chat_id,
        rich_message=rich_payload,
    ))
    user.menu_msg_id = res["message_id"]
    await session.commit()

@router.callback_query(F.data == "settings_menu")
async def show_settings(callback: CallbackQuery, session: AsyncSession, bot: Bot):
    user = await session.scalar(select(User).where(User.tg_id == callback.from_user.id))
    await render_settings_screen(bot, callback.message.chat.id, user, session)
    await callback.answer()

@router.callback_query(F.data.startswith("set_tz:"))
async def set_timezone(callback: CallbackQuery, session: AsyncSession, bot: Bot):
    try:
        offset = int(callback.data.split(":")[1])
    except (ValueError, IndexError):
        logger.warning("Некорректные callback-данные set_tz: %s", callback.data)
        await callback.answer("Ошибка: некорректные данные.", show_alert=True)
        return

    if offset < -12 or offset > 14:
        await callback.answer("Часовой пояс должен быть в диапазоне UTC-12..UTC+14.", show_alert=True)
        return

    user = await session.scalar(select(User).where(User.tg_id == callback.from_user.id))
    user.tz_offset = offset
    await session.commit()
    await render_settings_screen(bot, callback.message.chat.id, user, session)
    await callback.answer(f"Часовой пояс: UTC+{offset}")

@router.callback_query(F.data == "toggle_notif")
async def toggle_notifications(callback: CallbackQuery, session: AsyncSession, bot: Bot):
    user = await session.scalar(select(User).where(User.tg_id == callback.from_user.id))
    user.notifications_on = not user.notifications_on
    await session.commit()
    await render_settings_screen(bot, callback.message.chat.id, user, session)
    status_text = "Уведомления включены" if user.notifications_on else "Уведомления выключены"
    await callback.answer(status_text)
