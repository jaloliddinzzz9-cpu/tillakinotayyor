"""
ProKinoBot — Kanalga avtomatik kino e'lon posti yuborish.

Yangi kino qo'shilganda yoki yangi qism qo'shilganda shu funksiya chaqiriladi.
Format rasmda ko'rsatilgan AniStark uslubiga o'xshash: poster + nom + til/qism/janr/kanal
ma'lumotlari + "Tomosha qilish" tugmasi (deep link orqali botga olib boradi).

Eslatma: Telegram'da postga emoji-reaksiyalarni (⭐❤️😄...) dastur orqali oldindan
"bosib qo'yish" imkoni yo'q — ular faqat foydalanuvchilar tomonidan bosiladi.
Lekin qaysi reaksiyalar ko'rinishini administrator kanal sozlamalaridan
(Telegram ilovasi: Kanal → Administrators → Permissions → Reactions) yoqib qo'yadi.
Bot esa shunchaki chiroyli formatlangan post yuboradi, qolganini foydalanuvchilar bosadi.
"""
import logging

from aiogram import Bot

from config import config
from database.models import Movie
from keyboards.movie import channel_post_kb

logger = logging.getLogger(__name__)


def _build_caption(movie: Movie, is_new_episode: bool = False) -> str:
    genre_name = movie.genre.name if movie.genre else "—"
    parts_count = len(movie.episodes)

    header = "🆕 Yangi qism qo'shildi!" if is_new_episode else "🎬 Yangi kino qo'shildi!"
    channel_line = f"📢 Kanal: {config.POST_CHANNEL}" if config.POST_CHANNEL else ""

    return (
        f"<b>{header}</b>\n\n"
        f"🎬 <b>{movie.title}</b>\n"
        f"━━━━━━━━━━━━━━\n"
        f"🌐 Tili: O'zbek tilida\n"
        f"📺 Qism: {parts_count}\n"
        f"🎭 Janri: {genre_name}\n"
        f"{channel_line}\n"
        f"━━━━━━━━━━━━━━\n\n"
        f"{movie.description or ''}"
    ).strip()


async def post_movie_to_channel(bot: Bot, movie: Movie, is_new_episode: bool = False) -> None:
    """Kanalga kino postini yuboradi. POST_CHANNEL yoki BOT_USERNAME
    sozlanmagan bo'lsa, jim o'tkazib yuboradi (xato chiqarmaydi)."""
    if not config.POST_CHANNEL:
        logger.info("POST_CHANNEL sozlanmagan — kanalga post yuborilmadi.")
        return
    if not config.BOT_USERNAME:
        logger.warning("BOT_USERNAME sozlanmagan — deep link tugmasi ishlamaydi.")
        return

    caption = _build_caption(movie, is_new_episode=is_new_episode)
    kb = channel_post_kb(movie, bot_username=config.BOT_USERNAME)

    try:
        if movie.poster_file_id:
            await bot.send_photo(
                chat_id=config.POST_CHANNEL,
                photo=movie.poster_file_id,
                caption=caption,
                reply_markup=kb,
            )
        else:
            await bot.send_message(chat_id=config.POST_CHANNEL, text=caption, reply_markup=kb)
    except Exception as e:
        logger.error(f"Kanalga post yuborishda xatolik: {e}")
