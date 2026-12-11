from datetime import timedelta
from typing import Any
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.exceptions import TelegramBadRequest, TelegramNotFound
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import logging

logger = logging.getLogger(__name__)

from database.models import User, Note
from config import settings
from bot.handlers.tasks import EditMessageRichMessage, SendRichMessage, spacer_block

router = Router()

class NoteStates(StatesGroup):
    waiting_for_note_content = State()

def build_notes_list_payload(notes: list[Note], notice: str = "") -> dict[str, Any]:
    """Собирает карточку списка заметок Rich Message с кнопками внутри."""
    blocks: list[dict[str, Any]] = []

    header = "📝 Ваши заметки"
    if notice:
        header += f"  |  {notice}"

    blocks.append({
        "type": "heading",
        "size": 3,
        "text": header
    })

    blocks.append(spacer_block())

    if not notes:
        blocks.append({
            "type": "paragraph",
            "text": "Заметок пока нет. Нажмите кнопку ниже или отправьте в чат сообщение, начиная со знака ?"
        })
    else:
        for n in notes:
            preview = n.content.replace("\n", " ").strip()
            if len(preview) > 32:
                preview = preview[:32] + "..."
            blocks.append({
                "type": "buttons",
                "buttons": [
                    {
                        "text": f"📄 {preview}",
                        "callback_data": f"view_note:{n.id}"
                    }
                ]
            })

    blocks.append(spacer_block())

    blocks.append({
        "type": "buttons",
        "buttons": [
            {
                "text": "➕ Новая заметка",
                "callback_data": "add_note",
                "style": "primary"
            },
            {
                "text": "↩ В планер",
                "callback_data": "tab:day"
            }
        ]
    })

    return {"blocks": blocks}

def build_add_note_payload() -> dict[str, Any]:
    """Экран ожидания ввода текста новой заметки внутри того же сообщения."""
    return {
        "blocks": [
            {
                "type": "heading",
                "size": 3,
                "text": "✍️ Новая заметка"
            },
            spacer_block(),
            {
                "type": "paragraph",
                "text": "Отправьте текст вашей заметки следующим сообщением в чат.\nОно сразу сохранится и исчезнет из ленты."
            },
            spacer_block(),
            {
                "type": "buttons",
                "buttons": [
                    {
                        "text": "❌ Отмена",
                        "callback_data": "notes_menu",
                        "style": "danger"
                    }
                ]
            }
        ]
    }

def build_view_note_payload(note: Note, tz_offset: int) -> dict[str, Any]:
    """Экран чтения конкретной заметки."""
    local_dt = note.created_at + timedelta(hours=tz_offset)
    date_str = local_dt.strftime("%d.%m.%Y в %H:%M")

    return {
        "blocks": [
            {
                "type": "heading",
                "size": 3,
                "text": f"📄 Заметка от {date_str}"
            },
            spacer_block(),
            {
                "type": "paragraph",
                "text": note.content
            },
            spacer_block(),
            {
                "type": "buttons",
                "buttons": [
                    {
                        "text": "🗑 Удалить",
                        "callback_data": f"del_note:{note.id}",
                        "style": "danger"
                    },
                    {
                        "text": "↩ К списку",
                        "callback_data": "notes_menu"
                    }
                ]
            }
        ]
    }

async def render_notes_window(
    bot: Bot,
    chat_id: int,
    user: User,
    session: AsyncSession,
    rich_payload: dict[str, Any],
    fallback_text: str = "Заметки"
):
    """Универсальное обновление единого окна для раздела заметок."""
    if user.menu_msg_id:
        try:
            await bot(EditMessageRichMessage(
                chat_id=chat_id,
                message_id=user.menu_msg_id,
                text=fallback_text,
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

@router.callback_query(F.data == "notes_menu")
async def show_notes(callback: CallbackQuery, state: FSMContext, session: AsyncSession, bot: Bot):
    await state.clear()
    user = await session.scalar(select(User).where(User.tg_id == callback.from_user.id))
    notes = (await session.scalars(
        select(Note).where(Note.user_id == user.id).order_by(Note.created_at.desc())
    )).all()

    payload = build_notes_list_payload(notes)
    await render_notes_window(bot, callback.message.chat.id, user, session, payload)
    await callback.answer()

@router.callback_query(F.data == "add_note")
async def start_add_note(callback: CallbackQuery, state: FSMContext, session: AsyncSession, bot: Bot):
    user = await session.scalar(select(User).where(User.tg_id == callback.from_user.id))

    if not user.is_premium:
        notes_count = len((await session.scalars(
            select(Note).where(Note.user_id == user.id)
        )).all())
        if notes_count >= settings.FREE_MAX_NOTES:
            await callback.answer(
                f"🔒 Достигнут лимит ({settings.FREE_MAX_NOTES} заметок). Оформите PRO для безлимита!",
                show_alert=True
            )
            return

    await state.set_state(NoteStates.waiting_for_note_content)
    await render_notes_window(bot, callback.message.chat.id, user, session, build_add_note_payload())
    await callback.answer()

@router.message(NoteStates.waiting_for_note_content)
async def save_note(message: Message, state: FSMContext, session: AsyncSession, bot: Bot):
    user = await session.scalar(select(User).where(User.tg_id == message.from_user.id))

    # Удаляем сообщение пользователя из ленты чата
    try:
        await message.delete()
    except TelegramBadRequest:
        pass

    if not message.text:
        return

    new_note = Note(user_id=user.id, content=message.text.strip())
    session.add(new_note)
    await session.commit()
    await state.clear()

    notes = (await session.scalars(
        select(Note).where(Note.user_id == user.id).order_by(Note.created_at.desc())
    )).all()

    payload = build_notes_list_payload(notes, notice="Сохранено ✅")
    await render_notes_window(bot, message.chat.id, user, session, payload)

@router.callback_query(F.data.startswith("view_note:"))
async def view_note(callback: CallbackQuery, session: AsyncSession, bot: Bot):
    try:
        note_id = int(callback.data.split(":")[1])
    except (ValueError, IndexError):
        logger.warning("Некорректные callback-данные view_note: %s", callback.data)
        await callback.answer("Ошибка: некорректные данные.", show_alert=True)
        return
    user = await session.scalar(select(User).where(User.tg_id == callback.from_user.id))
    note = await session.scalar(select(Note).where(Note.id == note_id, Note.user_id == user.id))

    if not note:
        await callback.answer("Заметка не найдена.", show_alert=True)
        return

    payload = build_view_note_payload(note, user.tz_offset)
    await render_notes_window(bot, callback.message.chat.id, user, session, payload)
    await callback.answer()

@router.callback_query(F.data.startswith("del_note:"))
async def delete_note(callback: CallbackQuery, session: AsyncSession, bot: Bot):
    try:
        note_id = int(callback.data.split(":")[1])
    except (ValueError, IndexError):
        logger.warning("Некорректные callback-данные del_note: %s", callback.data)
        await callback.answer("Ошибка: некорректные данные.", show_alert=True)
        return
    user = await session.scalar(select(User).where(User.tg_id == callback.from_user.id))
    note = await session.scalar(select(Note).where(Note.id == note_id, Note.user_id == user.id))

    if note:
        await session.delete(note)
        await session.commit()

    notes = (await session.scalars(
        select(Note).where(Note.user_id == user.id).order_by(Note.created_at.desc())
    )).all()

    payload = build_notes_list_payload(notes, notice="Удалено 🗑")
    await render_notes_window(bot, callback.message.chat.id, user, session, payload)
    await callback.answer("🗑 Заметка удалена")
