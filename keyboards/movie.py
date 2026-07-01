"""
ProKinoBot — Kino kartochkasi va qism tanlash uchun inline klaviaturalar.
"""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database.models import Movie


def force_sub_kb(channels: list) -> InlineKeyboardMarkup:
    """Majburiy obuna bo'lmagan kanallar ro'yxati + 'Tekshirish' tugmasi."""
    builder = InlineKeyboardBuilder()
    for ch in channels:
        link = ch.invite_link or f"https://t.me/{ch.chat_id.lstrip('@')}"
        title = ch.title or ch.chat_id
        builder.row(InlineKeyboardButton(text=f"📢 {title}", url=link))
    builder.row(InlineKeyboardButton(text="✅ Tekshirish", callback_data="check_subs"))
    return builder.as_markup()


def channel_post_kb(movie: Movie, bot_username: str) -> InlineKeyboardMarkup:
    """Kanal postidagi 'Tomosha qilish' tugmasi — bosilganda botga deep link orqali
    o'tadi va kino kodi avtomatik yuboriladi (/start <code>)."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="▶️ Tomosha qilish",
            url=f"https://t.me/{bot_username}?start={movie.code}",
        )
    )
    return builder.as_markup()


def movie_card_kb(movie: Movie, is_favorite: bool = False, is_watch_later: bool = False) -> InlineKeyboardMarkup:
    """Kino kartochkasi ostidagi tugmalar: agar 1ta qism bo'lsa 'Tomosha qilish',
    bir nechta bo'lsa qismlar ro'yxati alohida chiqariladi (episodes_kb orqali)."""
    builder = InlineKeyboardBuilder()

    fav_text = "💔 Sevimlilardan o'chirish" if is_favorite else "❤️ Sevimlilarga qo'shish"
    wl_text = "✅ Keyinroq ko'rishdan o'chirish" if is_watch_later else "🕘 Keyinroq ko'rish"
    builder.row(InlineKeyboardButton(text=fav_text, callback_data=f"fav:{movie.id}"))
    builder.row(InlineKeyboardButton(text=wl_text, callback_data=f"wl:{movie.id}"))

    if len(movie.episodes) == 1:
        builder.row(
            InlineKeyboardButton(text="▶️ Tomosha qilish", callback_data=f"watch:{movie.id}:{movie.episodes[0].id}")
        )
    elif len(movie.episodes) > 1:
        builder.row(
            InlineKeyboardButton(text=f"📺 Qismlar ({len(movie.episodes)})", callback_data=f"episodes:{movie.id}")
        )

    return builder.as_markup()


def episodes_kb(movie: Movie) -> InlineKeyboardMarkup:
    """Bir nechta qismi bor kino uchun qismlar ro'yxati."""
    builder = InlineKeyboardBuilder()
    for ep in movie.episodes:
        label = ep.title or f"{ep.part_number}-qism"
        builder.row(InlineKeyboardButton(text=f"▶️ {label}", callback_data=f"watch:{movie.id}:{ep.id}"))
    builder.row(InlineKeyboardButton(text="◀️ Orqaga", callback_data=f"back_to_card:{movie.id}"))
    return builder.as_markup()


def catalog_pagination_kb(page: int, total_pages: int, prefix: str = "catalog") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"{prefix}:{page - 1}"))
    nav_row.append(InlineKeyboardButton(text=f"{page + 1}/{max(total_pages, 1)}", callback_data="noop"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"{prefix}:{page + 1}"))
    builder.row(*nav_row)
    return builder.as_markup()


def movie_list_kb(movies: list[Movie], page: int, total_pages: int, prefix: str) -> InlineKeyboardMarkup:
    """Har bir kino alohida tugma sifatida (bosilganda kartochkasi ochiladi) + sahifalash."""
    builder = InlineKeyboardBuilder()
    for m in movies:
        builder.row(InlineKeyboardButton(text=f"🎬 {m.title} ({m.year or '—'})", callback_data=f"open_movie:{m.id}"))

    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"{prefix}:{page - 1}"))
    nav_row.append(InlineKeyboardButton(text=f"{page + 1}/{max(total_pages, 1)}", callback_data="noop"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"{prefix}:{page + 1}"))
    if nav_row:
        builder.row(*nav_row)

    return builder.as_markup()


def genre_select_kb(genres: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for g in genres:
        builder.row(InlineKeyboardButton(text=f"🎭 {g.name}", callback_data=f"genre_filter:{g.id}:0"))
    return builder.as_markup()


def year_select_kb(years: list[int]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    row = []
    for y in years:
        row.append(InlineKeyboardButton(text=str(y), callback_data=f"year_filter:{y}:0"))
        if len(row) == 4:
            builder.row(*row)
            row = []
    if row:
        builder.row(*row)
    return builder.as_markup()
