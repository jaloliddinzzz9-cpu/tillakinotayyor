"""
ProKinoBot — Kino kartochkasini chiqarish uchun umumiy funksiya.
start.py va catalog.py ikkalasi ham shu yerdan foydalanadi (aylanma import bo'lmasligi uchun).
"""
from aiogram.types import CallbackQuery
from sqlalchemy import select

from database.crud import is_in_watch_later
from database.models import Favorite
from keyboards.movie import movie_card_kb


def movie_caption(movie) -> str:
    genre_name = movie.genre.name if movie.genre else "—"
    year = movie.year or "—"
    parts_info = f"📺 Qismlar soni: {len(movie.episodes)}" if len(movie.episodes) > 1 else ""
    return (
        f"🎬 <b>{movie.title}</b> ({year})\n"
        f"🎭 Janr: {genre_name}\n"
        f"🔢 Kod: <code>{movie.code}</code>\n"
        f"👁 Ko'rishlar: {movie.views_count}\n"
        f"{parts_info}\n\n"
        f"{movie.description or ''}"
    )


async def is_favorite(session, user_id: int, movie_id: int) -> bool:
    result = await session.execute(
        select(Favorite).where(Favorite.user_id == user_id, Favorite.movie_id == movie_id)
    )
    return result.scalar_one_or_none() is not None


async def send_movie_card(message_or_callback, movie, session, db_user_id: int) -> None:
    is_fav = await is_favorite(session, db_user_id, movie.id)
    is_wl = await is_in_watch_later(session, db_user_id, movie.id)
    caption = movie_caption(movie)
    kb = movie_card_kb(movie, is_favorite=is_fav, is_watch_later=is_wl)

    target = message_or_callback.message if isinstance(message_or_callback, CallbackQuery) else message_or_callback

    if movie.poster_file_id:
        await target.answer_photo(photo=movie.poster_file_id, caption=caption, reply_markup=kb)
    else:
        await target.answer(caption, reply_markup=kb)
