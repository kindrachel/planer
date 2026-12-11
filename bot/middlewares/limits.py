from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery
from sqlalchemy import select, func
from database.models import User, Task
from config import settings

class SubscriptionCheckMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[CallbackQuery, Dict[str, Any]], Awaitable[Any]],
        event: CallbackQuery,
        data: Dict[str, Any]
    ) -> Any:
        # Проверяем только при попытке добавить задачу
        if event.data and event.data.startswith("add_task:"):
            session = data["session"]
            period = event.data.split(":")[1]
            
            user = await session.scalar(select(User).where(User.tg_id == event.from_user.id))
            
            if user and not user.is_premium:
                # Запрещаем планирование на год для бесплатных пользователей
                if period == "year":
                    await event.answer("🔒 Планирование на год доступно только в PRO-версии!", show_alert=True)
                    return
                
                # Считаем текущие задачи пользователя в этом периоде
                count = await session.scalar(
                    select(func.count(Task.id)).where(
                        Task.user_id == user.id, 
                        Task.period_type == period,
                        Task.is_done == False
                    )
                )
                if count >= settings.FREE_MAX_TASKS_PER_PERIOD:
                    await event.answer(
                        f"🔒 Достигнут лимит ({settings.FREE_MAX_TASKS_PER_PERIOD} активных задач). Оформите PRO для безлимита!", 
                        show_alert=True
                    )
                    return

        return await handler(event, data)
