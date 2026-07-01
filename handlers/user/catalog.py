"""
ProKinoBot — Kino kodi orqali topish, katalog va tomosha qilish handlerlari.

Bu fayl loyihaning markazi: foydalanuvchi kod yuborganda Movie + uning
Episode'lari topiladi va qism soniga qarab to'g'ri javob beriladi.
"""
from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from database.crud import (
    add_history,
    get_movie_by_code,
    get_movie_by_id,
    get_movies_paginated,
    get_or_create_user,
    get_random_movie,
    increment_views,
    is_in_watch_later,
    toggle_favorite,
    toggle_watch_later,
)
from database.engine import get_session
from keyboards.movie import catalog_pagination_kb, episodes_kb, movie_card_kb
from utils.movie_display import is_favorite, send_movie_card

router = Router(name="catalog")


# ---------------------------------------------------------------------------
# Kod orqali qidirish — har qanday raqamli xabar kino kodi sifatida qaraladi
# ---------------------------------------------------------------------------
@router.message(F.text.regexp(r"^\d{1,16}$"))
async def search_by_code(message: Message) -> None:
    from aiogram.types import InlineKeyboardButton
    from aiogram.utils.keyboard import InlineKeyboardBuilder

    code = message.text.strip()
    async with get_session() as session:
        movie = await get_movie_by_code(session, code)
        if movie is None:
            builder = InlineKeyboardBuilder()
            builder.row(InlineKeyboardButton(text="📩 Buyurtma berish", callback_data=f"request_movie:{code}"))
            await message.answer(
                f"❌ <code>{code}</code> kodli kino topilmadi.\nKodni tekshirib qaytadan urinib ko'ring.",
                reply_markup=builder.as_markup(),
            )
            return

        user = await get_or_create_user(session, message.from_user.id, message.from_user.username, message.from_user.full_name)
        await send_movie_card(message, movie, session, user.id)


# ---------------------------------------------------------------------------
# Tomosha qilish — file_id orqali videoni yuborish
# ---------------------------------------------------------------------------
@router.callback_query(F.data.startswith("watch:"))
async def watch_episode(callback: CallbackQuery) -> None:
    _, movie_id_str, episode_id_str = callback.data.split(":")
    movie_id, episode_id = int(movie_id_str), int(episode_id_str)

    async with get_session() as session:
        movie = await get_movie_by_id(session, movie_id)
        episode = next((e for e in movie.episodes if e.id == episode_id), None)
        if episode is None:
            await callback.answer("❌ Qism topilmadi", show_alert=True)
            return

        user = await get_or_create_user(session, callback.from_user.id, callback.from_user.username, callback.from_user.full_name)

        await callback.message.answer_video(
            video=episode.file_id,
            caption=f"🎬 {movie.title} — {episode.title or f'{episode.part_number}-qism'}",
        )
        await increment_views(session, movie_id)
        await add_history(session, user.id, movie_id, episode_id)

    await callback.answer()


# ---------------------------------------------------------------------------
# Qismlar ro'yxatini ko'rsatish
# ---------------------------------------------------------------------------
@router.callback_query(F.data.startswith("episodes:"))
async def show_episodes(callback: CallbackQuery) -> None:
    movie_id = int(callback.data.split(":")[1])
    async with get_session() as session:
        movie = await get_movie_by_id(session, movie_id)

    await callback.message.edit_reply_markup(reply_markup=episodes_kb(movie))
    await callback.answer()


@router.callback_query(F.data.startswith("back_to_card:"))
async def back_to_card(callback: CallbackQuery) -> None:
    movie_id = int(callback.data.split(":")[1])
    async with get_session() as session:
        movie = await get_movie_by_id(session, movie_id)
        user = await get_or_create_user(session, callback.from_user.id, callback.from_user.username, callback.from_user.full_name)
        fav = await is_favorite(session, user.id, movie.id)
        wl = await is_in_watch_later(session, user.id, movie.id)

    await callback.message.edit_reply_markup(reply_markup=movie_card_kb(movie, is_favorite=fav, is_watch_later=wl))
    await callback.answer()


# ---------------------------------------------------------------------------
# Sevimlilar
# ---------------------------------------------------------------------------
@router.callback_query(F.data.startswith("fav:"))
async def toggle_fav(callback: CallbackQuery) -> None:
    movie_id = int(callback.data.split(":")[1])
    async with get_session() as session:
        user = await get_or_create_user(session, callback.from_user.id, callback.from_user.username, callback.from_user.full_name)
        added = await toggle_favorite(session, user.id, movie_id)
        movie = await get_movie_by_id(session, movie_id)
        wl = await is_in_watch_later(session, user.id, movie.id)

    await callback.message.edit_reply_markup(reply_markup=movie_card_kb(movie, is_favorite=added, is_watch_later=wl))
    await callback.answer("❤️ Sevimlilarga qo'shildi" if added else "💔 Sevimlilardan o'chirildi")


# ---------------------------------------------------------------------------
# Keyinroq ko'rish
# ---------------------------------------------------------------------------
@router.callback_query(F.data.startswith("wl:"))
async def toggle_wl(callback: CallbackQuery) -> None:
    movie_id = int(callback.data.split(":")[1])
    async with get_session() as session:
        user = await get_or_create_user(session, callback.from_user.id, callback.from_user.username, callback.from_user.full_name)
        added = await toggle_watch_later(session, user.id, movie_id)
        movie = await get_movie_by_id(session, movie_id)
        fav = await is_favorite(session, user.id, movie.id)

    await callback.message.edit_reply_markup(reply_markup=movie_card_kb(movie, is_favorite=fav, is_watch_later=added))
    await callback.answer("🕘 Keyinroq ko'rish ro'yxatiga qo'shildi" if added else "✅ Ro'yxatdan o'chirildi")


# ---------------------------------------------------------------------------
# Tasodifiy kino
# ---------------------------------------------------------------------------
@router.message(F.text == "🎲 Tasodifiy")
async def random_movie(message: Message) -> None:
    async with get_session() as session:
        movie = await get_random_movie(session)
        if movie is None:
            await message.answer("Hozircha kinolar mavjud emas.")
            return

        user = await get_or_create_user(session, message.from_user.id, message.from_user.username, message.from_user.full_name)
        try:
            await send_movie_card(message, movie, session, user.id)
        except Exception:
            caption = (
                f"🎬 <b>{movie.title}</b> ({movie.year or '—'})\n"
                f"🔢 Kod: <code>{movie.code}</code>\n\n"
                "Tomosha qilish uchun kodni yuboring."
            )
            await message.answer(caption, reply_markup=movie_card_kb(movie, is_favorite=False, is_watch_later=False))


# ---------------------------------------------------------------------------
# Katalog (sahifalangan)
# ---------------------------------------------------------------------------
@router.message(F.text == "🎬 Katalog")
async def show_catalog(message: Message) -> None:
    await render_catalog_page(message, page=0)


@router.callback_query(F.data.startswith("catalog:"))
async def catalog_page_callback(callback: CallbackQuery) -> None:
    page = int(callback.data.split(":")[1])
    await render_catalog_page(callback, page=page, edit=True)
    await callback.answer()


async def render_catalog_page(
    message_or_callback,
    page: int,
    edit: bool = False,
    genre_id: int | None = None,
    year: int | None = None,
    order_by: str = "newest",
    callback_prefix: str = "catalog",
    title: str = "🎬 Kinolar katalogi",
) -> None:
    from config import config

    async with get_session() as session:
        movies, total = await get_movies_paginated(
            session, page=page, page_size=config.PAGE_SIZE, genre_id=genre_id, year=year, order_by=order_by
        )

    if not movies:
        text = f"<b>{title}</b>\n\nHozircha kinolar mavjud emas."
    else:
        lines = [f"<b>{title}</b>\n"]
        for m in movies:
            lines.append(f"<code>{m.code}</code> — {m.title} ({m.year or '—'})")
        lines.append("\n👆 Tomosha qilish uchun kodni nusxalab yuboring.")
        text = "\n".join(lines)

    total_pages = (total + config.PAGE_SIZE - 1) // config.PAGE_SIZE
    kb = catalog_pagination_kb(page, total_pages, prefix=callback_prefix)

    target = message_or_callback.message if isinstance(message_or_callback, CallbackQuery) else message_or_callback
    if edit:
        await target.edit_text(text, reply_markup=kb)
    else:
        await target.answer(text, reply_markup=kb)
