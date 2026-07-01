"""
ProKinoBot — /start va asosiy menyu handlerlari.
Shuningdek, kanal postidagi "Tomosha qilish" tugmasi orqali kelgan
deep link (/start <kino_kodi>) shu yerda qayta ishlanadi.
"""
from aiogram import F, Router
from aiogram.filters import CommandObject, CommandStart
from aiogram.types import CallbackQuery, Message

from database.crud import get_movie_by_code, get_or_create_user
from database.engine import get_session
from keyboards.user_main import main_menu_kb
from utils.force_sub import get_unsubscribed_channels

router = Router(name="start")


@router.message(CommandStart(deep_link=True))
async def cmd_start_deep_link(message: Message, command: CommandObject) -> None:
    """Kanal postidagi 'Tomosha qilish' tugmasi orqali kelgan foydalanuvchi
    uchun — kino kodi avtomatik ravishda kartochka sifatida ko'rsatiladi."""
    async with get_session() as session:
        user = await get_or_create_user(
            session,
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
        )

        code = command.args.strip()
        movie = await get_movie_by_code(session, code)

        if movie is None:
            await message.answer(
                f"Salom, {message.from_user.first_name}! 🎬\n\n"
                f"❌ Afsuski, <code>{code}</code> kodli kino topilmadi.",
                reply_markup=main_menu_kb(),
            )
            return

        # Umumiy modul orqali kartochka chiqaramiz (aylanma import bo'lmasligi uchun)
        from utils.movie_display import send_movie_card

        await message.answer(f"Salom, {message.from_user.first_name}! 🎬", reply_markup=main_menu_kb())
        await send_movie_card(message, movie, session, user.id)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    async with get_session() as session:
        await get_or_create_user(
            session,
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
        )

        from database.crud import get_setting

        custom_text = await get_setting(session, "welcome_text")
        media_file_id = await get_setting(session, "welcome_media_file_id")
        media_type = await get_setting(session, "welcome_media_type")

    text = custom_text or (
        f"Salom, {message.from_user.first_name}! 🎬\n\n"
        "<b>ProKinoBot</b>ga xush kelibsiz!\n"
        "Bu yerda minglab kinolarni topib, bevosita botda tomosha qilishingiz mumkin.\n\n"
        "Kino kodini yuboring yoki pastdagi menyudan foydalaning 👇"
    )

    if media_file_id and media_type == "photo":
        await message.answer_photo(photo=media_file_id, caption=text, reply_markup=main_menu_kb())
    elif media_file_id and media_type == "video":
        await message.answer_video(video=media_file_id, caption=text, reply_markup=main_menu_kb())
    else:
        await message.answer(text, reply_markup=main_menu_kb())


@router.message(F.text == "👤 Profil")
async def show_profile(message: Message) -> None:
    async with get_session() as session:
        user = await get_or_create_user(
            session,
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
        )

    vip_status = "✅ Faol" if user.is_vip else "❌ Yo'q"
    await message.answer(
        f"👤 <b>Profilingiz</b>\n\n"
        f"🆔 ID: <code>{user.telegram_id}</code>\n"
        f"🌐 Til: {user.language}\n"
        f"💎 VIP: {vip_status}\n"
        f"📅 Ro'yxatdan o'tgan: {user.joined_at.strftime('%d.%m.%Y')}"
    )


@router.callback_query(F.data == "noop")
async def noop_callback(callback: CallbackQuery) -> None:
    await callback.answer()


@router.callback_query(F.data == "check_subs")
async def check_subs(callback: CallbackQuery) -> None:
    unsubscribed = await get_unsubscribed_channels(callback.bot, callback.from_user.id)

    if unsubscribed:
        await callback.answer("❌ Hali barcha kanallarga obuna bo'lmagansiz!", show_alert=True)
        return

    await callback.answer("✅ Obuna tasdiqlandi!")
    await callback.message.delete()
    await callback.message.answer(
        "✅ Rahmat! Endi botdan to'liq foydalanishingiz mumkin.\n\n"
        "Kino kodini yuboring yoki pastdagi menyudan foydalaning 👇",
        reply_markup=main_menu_kb(),
    )
