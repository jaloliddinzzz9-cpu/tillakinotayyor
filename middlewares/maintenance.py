"""
ProKinoBot — Texnik uzilish (maintenance mode) middleware'i.

Agar admin "Texnik uzilish"ni yoqsa, oddiy foydalanuvchilar botdan foydalana olmaydi
(adminlar bundan ozod — ular botni boshqarishda davom etadi).
"""
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from config import config
from database.crud import get_setting
from database.engine import get_session


class MaintenanceMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is None:
            return await handler(event, data)

        # Adminlar texnik uzilishdan ozod — botni boshqarishda davom etadi
        if user.id in config.ADMIN_IDS:
            return await handler(event, data)

        async with get_session() as session:
            maintenance = await get_setting(session, "maintenance_mode")

        if maintenance != "1":
            return await handler(event, data)

        text = "🔧 Bot hozirda texnik ishlar tufayli vaqtincha ishlamayapti. Iltimos, keyinroq urinib ko'ring."

        if isinstance(event, Message):
            await event.answer(text)
        elif isinstance(event, CallbackQuery):
            await event.answer(text, show_alert=True)

        return None
