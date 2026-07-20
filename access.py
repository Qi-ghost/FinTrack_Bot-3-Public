from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery

import config


class AccessMiddleware(BaseMiddleware):
    """Пропускает только пользователей из config.ALLOWED_USERS.
    Если ALLOWED_USERS пуст — доступ открыт всем (используйте на свой риск)."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        if config.ALLOWED_USERS:
            user = data.get("event_from_user")
            if user is None or user.id not in config.ALLOWED_USERS:
                if isinstance(event, Message):
                    await event.answer("⛔ Доступ запрещён.")
                elif isinstance(event, CallbackQuery):
                    await event.answer("⛔ Доступ запрещён.", show_alert=True)
                return
        return await handler(event, data)
