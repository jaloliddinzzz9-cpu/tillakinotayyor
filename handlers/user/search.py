"""
ProKinoBot — "🔍 Qidiruv" tugmasi: kino nomi bo'yicha qidirish (FSM orqali).
"""
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton

from database.crud import get_movie_by_code, get_or_create_user, search_movies_by_title
from database.engine import get_session
from keyboards.movie import movie_list_kb
from states.admin_states import SearchMovie
from utils.movie_display import send_movie_card

router = Router(name="search")


def _cancel_search_kb():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="❌ Bekor qilish", callback_data="search_cancel"))
    return builder.as_markup()


@router.message(F.text == "🔍 Qidiruv")
async def start_search(message: Message, state: FSMContext) -> None:
    await state.set_state(SearchMovie.waiting_query)
    await message.answer(
        "🔍 Qidirmoqchi bo'lgan kino kodi yoki nomini yuboring.", reply_markup=_cancel_search_kb()
    )


@router.callback_query(F.data == "search_cancel")
async def cancel_search(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("❌ Qidiruv bekor qilindi.")
    await callback.answer()


@router.message(SearchMovie.waiting_query, F.text)
async def process_search(message: Message, state: FSMContext) -> None:
    query = message.text.strip()
    await state.clear()

    async with get_session() as session:
        user = await get_or_create_user(session, message.from_user.id, message.from_user.username, message.from_user.full_name)

        if query.isdigit():
            movie = await get_movie_by_code(session, query)
            if movie is not None:
                await send_movie_card(message, movie, session, user.id)
                return

        movies = await search_movies_by_title(session, query, limit=15)

    if not movies:
        await message.answer(
            f"❌ \"{query}\" bo'yicha hech narsa topilmadi.\n"
            "Kino kodi yoki nomini qaytadan kiriting."
        )
        return

    text = f"🔍 \"<b>{query}</b>\" bo'yicha natijalar:"
    await message.answer(text, reply_markup=movie_list_kb(movies, page=0, total_pages=1, prefix="searchlist"))
