"""
ProKinoBot — Admin: Kino tahrirlash, klonlash, tezkor topish, analitika.
"""
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from database.crud import (
    clone_movie,
    get_movie_analytics,
    get_movie_by_code,
    get_movie_by_id,
    get_or_create_genre,
    toggle_movie_published,
    update_movie_field,
)
from database.engine import get_session
from keyboards.admin_panel import (
    admin_main_kb,
    admin_movie_detail_kb,
    cancel_fsm_kb,
    edit_movie_fields_kb,
)
from states.admin_states import AdminMovieSearch, CloneMovie, EditMovie
from utils.filters import IsAdmin

router = Router(name="admin_edit")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

_FIELD_LABELS = {
    "title": "nomi",
    "description": "tavsifi",
    "year": "yili",
    "poster_file_id": "posteri",
    "genre_id": "janri",
}


# ===========================================================================
# KINO TOPISH (tezkor, kod yoki nom bo'yicha)
# ===========================================================================
@router.callback_query(F.data == "adm:find_movie")
async def find_movie_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminMovieSearch.waiting_query)
    await callback.message.edit_text(
        "🔎 Qidirilayotgan kino kodini yoki nomini yuboring.", reply_markup=cancel_fsm_kb()
    )
    await callback.answer()


@router.message(AdminMovieSearch.waiting_query, F.text)
async def find_movie_process(message: Message, state: FSMContext) -> None:
    query = message.text.strip()
    data = await state.get_data()
    intent = data.get("intent", "find")
    await state.clear()

    async with get_session() as session:
        movie = None
        if query.isdigit():
            movie = await get_movie_by_code(session, query)
        if movie is None:
            from database.crud import search_movies_by_title

            results = await search_movies_by_title(session, query, limit=10)
            if not results:
                await message.answer(f"❌ \"{query}\" bo'yicha hech narsa topilmadi.", reply_markup=admin_main_kb())
                return
            if len(results) == 1:
                movie = results[0]
            else:
                from keyboards.admin_panel import admin_movies_list_kb

                await message.answer(
                    f"🔎 \"{query}\" bo'yicha {len(results)} ta natija topildi:",
                    reply_markup=admin_movies_list_kb(results, page=0, total_pages=1),
                )
                return

    if intent == "analytics":
        async with get_session() as session:
            stats = await get_movie_analytics(session, movie.id)

        text = (
            f"📈 <b>{stats['movie'].title}</b> — analitika\n\n"
            f"👁 Ko'rishlar: {stats['views_count']}\n"
            f"❤️ Sevimlilarga qo'shilgan: {stats['favorites_count']}\n"
            f"🕘 Keyinroq ko'rishda: {stats['watch_later_count']}\n"
            f"💬 Izohlar soni: {stats['comments_count']}\n"
            f"▶️ Tomosha qilingan martalar: {stats['watch_events']}\n"
        )
        await message.answer(text, reply_markup=admin_movie_detail_kb(movie.id))
        return

    text = (
        f"🎬 <b>{movie.title}</b>\n\n"
        f"🔢 Kod: <code>{movie.code}</code>\n"
        f"📅 Yil: {movie.year or '—'}\n"
        f"📺 Qismlar soni: {len(movie.episodes)}\n"
        f"👁 Ko'rishlar: {movie.views_count}\n"
    )
    await message.answer(text, reply_markup=admin_movie_detail_kb(movie.id))


# ===========================================================================
# KINO TAHRIRLASH
# ===========================================================================
@router.callback_query(F.data.startswith("adm:edit_movie:"))
async def edit_movie_menu(callback: CallbackQuery) -> None:
    movie_id = int(callback.data.split(":")[2])
    await callback.message.edit_text("✏️ Qaysi maydonni tahrirlaymiz?", reply_markup=edit_movie_fields_kb(movie_id))
    await callback.answer()


@router.callback_query(F.data == "adm:edit_movie_start")
async def edit_movie_start_search(callback: CallbackQuery, state: FSMContext) -> None:
    """Bosh menyudan 'Tahrirlash' bosilganda — avval kino qidiriladi."""
    await state.set_state(EditMovie.waiting_code)
    await callback.message.edit_text(
        "✏️ Tahrirlamoqchi bo'lgan kinoning kodini yuboring.", reply_markup=cancel_fsm_kb()
    )
    await callback.answer()


@router.message(EditMovie.waiting_code, F.text.regexp(r"^\d{1,16}$"))
async def edit_movie_search_by_code(message: Message, state: FSMContext) -> None:
    code = message.text.strip()
    await state.clear()

    async with get_session() as session:
        movie = await get_movie_by_code(session, code)

    if movie is None:
        await message.answer(f"❌ <code>{code}</code> kodli kino topilmadi.", reply_markup=admin_main_kb())
        return

    await message.answer(f"✏️ <b>{movie.title}</b> — qaysi maydonni tahrirlaymiz?", reply_markup=edit_movie_fields_kb(movie.id))


@router.message(EditMovie.waiting_code)
async def edit_movie_search_invalid(message: Message) -> None:
    await message.answer("❌ Kod faqat raqamlardan iborat.", reply_markup=cancel_fsm_kb())


@router.callback_query(F.data.startswith("adm:edit_field:"))
async def edit_field_start(callback: CallbackQuery, state: FSMContext) -> None:
    _, _, movie_id_str, field = callback.data.split(":")
    movie_id = int(movie_id_str)

    await state.update_data(movie_id=movie_id, field=field)
    await state.set_state(EditMovie.waiting_new_value)

    label = _FIELD_LABELS.get(field, field)
    hint = ""
    if field == "year":
        hint = " (4 xonali raqam, masalan 2024)"
    elif field == "poster_file_id":
        hint = " (rasm sifatida yuboring)"
    elif field == "genre_id":
        hint = " (janr nomini yuboring, mavjud bo'lmasa yangi yaratiladi)"

    await callback.message.edit_text(f"✏️ Yangi {label} qiymatini yuboring{hint}.", reply_markup=cancel_fsm_kb())
    await callback.answer()


@router.message(EditMovie.waiting_new_value, F.photo)
async def edit_field_photo(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    if data["field"] != "poster_file_id":
        await message.answer("❌ Bu maydon uchun rasm emas, matn kerak.", reply_markup=cancel_fsm_kb())
        return
    await _save_field(message, state, message.photo[-1].file_id)


@router.message(EditMovie.waiting_new_value, F.text)
async def edit_field_text(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    field = data["field"]
    raw_value = message.text.strip()

    if field == "year":
        if not raw_value.isdigit() or len(raw_value) != 4:
            await message.answer("❌ Yil 4 xonali raqam bo'lishi kerak.", reply_markup=cancel_fsm_kb())
            return
        value = int(raw_value)
    elif field == "genre_id":
        async with get_session() as session:
            genre = await get_or_create_genre(session, raw_value)
            value = genre.id
    else:
        value = raw_value

    await _save_field(message, state, value)


async def _save_field(message: Message, state: FSMContext, value) -> None:
    data = await state.get_data()
    async with get_session() as session:
        movie = await update_movie_field(session, data["movie_id"], data["field"], value)

    await state.clear()

    if movie is None:
        await message.answer("❌ Kino topilmadi.", reply_markup=admin_main_kb())
        return

    label = _FIELD_LABELS.get(data["field"], data["field"])
    await message.answer(f"✅ Kino {label} muvaffaqiyatli yangilandi.", reply_markup=admin_movie_detail_kb(movie.id))


@router.callback_query(F.data.startswith("adm:toggle_published:"))
async def toggle_published_cb(callback: CallbackQuery) -> None:
    movie_id = int(callback.data.split(":")[2])
    async with get_session() as session:
        movie = await toggle_movie_published(session, movie_id)

    if movie is None:
        await callback.answer("❌ Kino topilmadi", show_alert=True)
        return

    status = "nashr qilindi ✅" if movie.is_published else "yashirildi 🔒"
    await callback.answer(f"Kino {status}")
    await callback.message.edit_reply_markup(reply_markup=edit_movie_fields_kb(movie_id))


@router.callback_query(F.data.startswith("adm:toggle_vip_only:"))
async def toggle_vip_only_cb(callback: CallbackQuery) -> None:
    movie_id = int(callback.data.split(":")[2])
    async with get_session() as session:
        movie = await get_movie_by_id(session, movie_id)
        if movie is None:
            await callback.answer("❌ Kino topilmadi", show_alert=True)
            return
        await update_movie_field(session, movie_id, "is_vip_only", not movie.is_vip_only)

    await callback.answer("✅ VIP-only holati o'zgartirildi")
    await callback.message.edit_reply_markup(reply_markup=edit_movie_fields_kb(movie_id))


# ===========================================================================
# KINO KLONLASH (andoza sifatida tezkor nusxa yaratish)
# ===========================================================================
@router.callback_query(F.data == "adm:clone_movie")
async def clone_movie_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(CloneMovie.waiting_source_code)
    await callback.message.edit_text(
        "🧬 Nusxa olinadigan kinoning kodini yuboring.", reply_markup=cancel_fsm_kb()
    )
    await callback.answer()


@router.message(CloneMovie.waiting_source_code, F.text.regexp(r"^\d{1,16}$"))
async def clone_movie_source(message: Message, state: FSMContext) -> None:
    code = message.text.strip()
    async with get_session() as session:
        movie = await get_movie_by_code(session, code)

    if movie is None:
        await message.answer(f"❌ <code>{code}</code> kodli kino topilmadi.", reply_markup=cancel_fsm_kb())
        return

    await state.update_data(source_movie_id=movie.id, source_title=movie.title)
    await state.set_state(CloneMovie.waiting_new_code)
    await message.answer(
        f"🎬 <b>{movie.title}</b> topildi.\n\n🔢 Yangi nusxa uchun kod kiriting.", reply_markup=cancel_fsm_kb()
    )


@router.message(CloneMovie.waiting_source_code)
async def clone_movie_source_invalid(message: Message) -> None:
    await message.answer("❌ Kod faqat raqamlardan iborat.", reply_markup=cancel_fsm_kb())


@router.message(CloneMovie.waiting_new_code, F.text.regexp(r"^\d{1,16}$"))
async def clone_movie_finish(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    new_code = message.text.strip()

    async with get_session() as session:
        clone = await clone_movie(session, data["source_movie_id"], new_code)

    await state.clear()

    if clone is None:
        await message.answer("❌ Bu kod band yoki manba kino topilmadi.", reply_markup=admin_main_kb())
        return

    await message.answer(
        f"✅ <b>{clone.title}</b> yaratildi (kod: <code>{clone.code}</code>).\n\n"
        f"⚠️ Diqqat: video qism qo'shilmagan — \"📺 Qism qo'shish\" orqali video biriktiring.",
        reply_markup=admin_main_kb(),
    )


@router.message(CloneMovie.waiting_new_code)
async def clone_movie_finish_invalid(message: Message) -> None:
    await message.answer("❌ Kod faqat raqamlardan iborat.", reply_markup=cancel_fsm_kb())


# ===========================================================================
# KINO ANALITIKASI
# ===========================================================================
@router.callback_query(F.data == "adm:movie_analytics")
async def movie_analytics_start(callback: CallbackQuery, state: FSMContext) -> None:
    """Bosh menyudan 'Kino analitik' bosilganda — avval kino kodi so'raladi."""
    await state.set_state(AdminMovieSearch.waiting_query)
    await state.update_data(intent="analytics")
    await callback.message.edit_text(
        "📈 Analitikasini ko'rmoqchi bo'lgan kinoning kodini yuboring.", reply_markup=cancel_fsm_kb()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:analytics:"))
async def show_movie_analytics(callback: CallbackQuery) -> None:
    movie_id = int(callback.data.split(":")[2])
    async with get_session() as session:
        stats = await get_movie_analytics(session, movie_id)

    if not stats:
        await callback.answer("❌ Kino topilmadi", show_alert=True)
        return

    movie = stats["movie"]
    text = (
        f"📈 <b>{movie.title}</b> — analitika\n\n"
        f"👁 Ko'rishlar: {stats['views_count']}\n"
        f"❤️ Sevimlilarga qo'shilgan: {stats['favorites_count']}\n"
        f"🕘 Keyinroq ko'rishda: {stats['watch_later_count']}\n"
        f"💬 Izohlar soni: {stats['comments_count']}\n"
        f"▶️ Tomosha qilingan martalar: {stats['watch_events']}\n"
    )
    await callback.message.edit_text(text, reply_markup=admin_movie_detail_kb(movie_id))
    await callback.answer()
