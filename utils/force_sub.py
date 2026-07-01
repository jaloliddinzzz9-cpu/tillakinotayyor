"""
ProKinoBot — Majburiy obunani tekshirish.

get_unsubscribed_channels() — foydalanuvchi hali obuna bo'lmagan kanallar ro'yxatini qaytaradi.
Bo'sh ro'yxat = hammasiga obuna (yoki kanallar sozlanmagan).
"""
import logging

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest

from database.crud import get_all_force_sub_channels
from database.engine import get_session
from database.models import ForceSubChannel

logger = logging.getLogger(__name__)

_ALLOWED_STATUSES = {"member", "administrator", "creator"}


async def get_unsubscribed_channels(bot: Bot, user_id: int) -> list[ForceSubChannel]:
    async with get_session() as session:
        channels = await get_all_force_sub_channels(session)

    if not channels:
        return []

    unsubscribed: list[ForceSubChannel] = []
    for channel in channels:
        try:
            member = await bot.get_chat_member(chat_id=channel.chat_id, user_id=user_id)
            if member.status not in _ALLOWED_STATUSES:
                unsubscribed.append(channel)
        except TelegramBadRequest as e:
            # Bot kanalda admin emas yoki kanal noto'g'ri — bu holatda foydalanuvchini bloklamaymiz,
            # faqat log yozamiz, chunki bu admin xatosi, foydalanuvchi aybdor emas.
            logger.warning(f"Force-sub tekshirishda xatolik ({channel.chat_id}): {e}")

    return unsubscribed
