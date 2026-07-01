"""
ProKinoBot — Majburiy obuna middleware'i.

Har bir foydalanuvchi xabari/tugma bosishida ishga tushadi va agar foydalanuvchi
kerakli kanal(lar)ga obuna bo'lmagan bo'lsa, asosiy handlerni ishga tushirmasdan
obuna bo'lish talabini ko'rsatadi.

Adminlar va /addchannel, /delchannel kabi admin komandalar tekshiruvdan ozod (chunki
ular botni boshqarishga kerak, va ular allaqachon ADMIN_IDS ro'yxatida).
"""
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from config import config
from keyboards.movie import force_sub_kb
from utils.force_sub import get_unsubscribed_channels


class ForceSubMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is None:
            return await handler(event, data)

        # Adminlarni tekshirmaymiz — ular har doim botni boshqara olishi kerak
        if user.id in config.ADMIN_IDS:
            return await handler(event, data)

        # /start komandasi har doim ishlashi kerak (aks holda foydalanuvchi obuna
        # bo'lish tugmalarini ham ko'ra olmaydi — bu yerda hali sodir bo'lmagan bo'ladi)
        if isinstance(event, Message) and event.text and event.text.startswith("/start"):
            return await handler(event, data)

        # "Tekshirish" tugmasining o'zi ham keyin tekshiriladi (uning ichki logikasida),
        # shuning uchun bu yerda uni o'tkazib yuboramiz, lekin boshqa callbacklarni tekshiramiz
        if isinstance(event, CallbackQuery) and event.data == "check_subs":
            return await handler(event, data)

        bot = data["bot"]
        unsubscribed = await get_unsubscribed_channels(bot, user.id)

        if not unsubscribed:
            return await handler(event, data)

        text = (
            "🔒 <b>Botdan foydalanish uchun quyidagi kanal(lar)ga obuna bo'ling:</b>\n\n"
            "Obuna bo'lgach, \"✅ Tekshirish\" tugmasini bosing."
        )
        kb = force_sub_kb(unsubscribed)

        if isinstance(event, Message):
            await event.answer(text, reply_markup=kb)
        elif isinstance(event, CallbackQuery):
            await event.answer("🔒 Avval kerakli kanallarga obuna bo'ling", show_alert=True)
            await event.message.answer(text, reply_markup=kb)

        return None  # handlerni to'xtatamiz
