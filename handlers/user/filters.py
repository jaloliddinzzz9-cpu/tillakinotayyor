"""
ProKinoBot — "Janr bo'yicha" va "Yil bo'yicha" tugmalari.
Avval mavjud janrlar/yillar ro'yxati tugma sifatida chiqadi, tanlanganda
o'sha bo'yicha filtrlangan katalog (sahifalangan) ko'rsatiladi.
"""
from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from database.crud import get_genres_with_movies, get_all_years
from database.engine import get_session
from handlers.user.catalog import render_catalog_page
from keyboards.movie import genre_select_kb, year_select_kb

router = Router(name="filters")


# ---------------------------------------------------------------------------
# Janr bo'yicha
# ---------------------------------------------------------------------------
@router.message(F.text == "🎭 Janr bo'yicha")
async def choose_genre(message: Message) -> None:
    async with get_session() as session:
        genres = await get_genres_with_movies(session)

    if not genres:
        await message.answer("Hozircha janrlar mavjud emas.")
        return

    await message.answer("🎭 Janrni tanlang:", reply_markup=genre_select_kb(genres))


@router.callback_query(F.data.startswith("genre_filter:"))
async def genre_filter_page(callback: CallbackQuery) -> None:
    _, genre_id_str, page_str = callback.data.split(":")
    genre_id, page = int(genre_id_str), int(page_str)

    async with get_session() as session:
        from database.models import Genre

        genre = await session.get(Genre, genre_id)
        genre_name = genre.name if genre else "—"

    await render_catalog_page(
        callback,
        page=page,
        edit=True,
        genre_id=genre_id,
        callback_prefix=f"genre_filter:{genre_id}",
        title=f"🎭 Janr: {genre_name}",
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# Yil bo'yicha
# ---------------------------------------------------------------------------
@router.message(F.text == "📅 Yil bo'yicha")
async def choose_year(message: Message) -> None:
    async with get_session() as session:
        years = await get_all_years(session)

    if not years:
        await message.answer("Hozircha yillar bo'yicha ma'lumot mavjud emas.")
        return

    await message.answer("📅 Yilni tanlang:", reply_markup=year_select_kb(years))


@router.callback_query(F.data.startswith("year_filter:"))
async def year_filter_page(callback: CallbackQuery) -> None:
    _, year_str, page_str = callback.data.split(":")
    year, page = int(year_str), int(page_str)

    await render_catalog_page(
        callback,
        page=page,
        edit=True,
        year=year,
        callback_prefix=f"year_filter:{year}",
        title=f"📅 {year}-yil kinolari",
    )
    await callback.answer()
