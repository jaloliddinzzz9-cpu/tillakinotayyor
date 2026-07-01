"""
ProKinoBot — Foydalanuvchi tomonidan: kino buyurtma berish (topilmagan kod uchun),
shikoyat yuborish, kino ostiga izoh qoldirish.
"""
from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from database.crud import create_movie_request, create_report, get_or_create_user
from database.engine import get_session

router = Router(name="user_requests")


# ---------------------------------------------------------------------------
# Kino buyurtma berish (topilmagan kod bo'yicha)
# ---------------------------------------------------------------------------
@router.callback_query(F.data.startswith("request_movie:"))
async def request_movie(callback: CallbackQuery) -> None:
    code = callback.data.split(":", 1)[1]

    async with get_session() as session:
        user = await get_or_create_user(session, callback.from_user.id, callback.from_user.username, callback.from_user.full_name)
        await create_movie_request(session, user.id, text=f"Kod: {code}")

    await callback.answer("✅ So'rovingiz qabul qilindi, tez orada ko'rib chiqamiz!", show_alert=True)


# ---------------------------------------------------------------------------
# Shikoyat yuborish (/report komandasi orqali)
# ---------------------------------------------------------------------------
@router.message(F.text.startswith("/report"))
async def report_command(message: Message) -> None:
    text = message.text.replace("/report", "", 1).strip()

    if not text:
        await message.answer(
            "⚠️ Shikoyat yoki taklifingizni yozing.\n\nMasalan: <code>/report Video ishlamayapti</code>"
        )
        return

    async with get_session() as session:
        user = await get_or_create_user(session, message.from_user.id, message.from_user.username, message.from_user.full_name)
        await create_report(session, user.id, text=text)

    await message.answer("✅ Shikoyatingiz qabul qilindi, admin ko'rib chiqadi. Rahmat!")
