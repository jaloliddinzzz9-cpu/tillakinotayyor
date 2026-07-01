"""
ProKinoBot — Admin: Kino qo'shish va Qism qo'shish handlerlari.

Bu handlerlar ham komanda (/addmovie, /addepisode), ham admin panel tugmasi
(adm:add_movie, adm:add_episode) orqali ishga tushadi.

Eng muhim qism: "Qism qo'shish" — admin mavjud kino kodini kiritadi,
yangi video yuboradi va u avtomatik navbatdagi qism sifatida (2-qism, 3-qism...)
o'sha Movie'ga biriktiriladi. Bu orqali "1-qism chiqqan kino keyin 2-qismi
chiqishi mumkin" degan talab to'liq qoplanadi.
"""
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from database.crud import (
    add_episode,
    get_movie_by_code,
    get_movie_by_id,
    get_or_create_genre,
)
from database.engine import get_session
from database.models import Movie
from keyboards.admin_panel import admin_main_kb, cancel_fsm_kb, skip_or_cancel_kb
from states.admin_states import AddEpisode, AddMovie
from utils.channel_post import post_movie_to_channel
from utils.filters import IsAdmin

router = Router(name="admin_content")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


# ===========================================================================
# KINO QO'SHISH (yangi Movie + uning 1-qismi)
# ===========================================================================
async def _start_add_movie(target, state: FSMContext) -> None:
    await state.set_state(AddMovie.waiting_poster)
    text = "🖼 Kino posterini (rasm) yuboring."
    if isinstance(target, CallbackQuery):
        await target.message.edit_text(text, reply_markup=cancel_fsm_kb())
        await target.answer()
    else:
        await target.answer(text, reply_markup=cancel_fsm_kb())


@router.message(Command("addmovie"))
async def add_movie_cmd(message: Message, state: FSMContext) -> None:
    await _start_add_movie(message, state)


@router.callback_query(F.data == "adm:add_movie")
async def add_movie_cb(callback: CallbackQuery, state: FSMContext) -> None:
    await _start_add_movie(callback, state)


@router.message(AddMovie.waiting_poster, F.photo)
async def add_movie_poster(message: Message, state: FSMContext) -> None:
    await state.update_data(poster_file_id=message.photo[-1].file_id)
    await state.set_state(AddMovie.waiting_title)
    await message.answer("✏️ Kino nomini yuboring.", reply_markup=cancel_fsm_kb())


@router.message(AddMovie.waiting_poster)
async def add_movie_poster_invalid(message: Message) -> None:
    await message.answer("❌ Iltimos, rasm (poster) yuboring.", reply_markup=cancel_fsm_kb())


@router.message(AddMovie.waiting_title, F.text)
async def add_movie_title(message: Message, state: FSMContext) -> None:
    await state.update_data(title=message.text.strip())
    await state.set_state(AddMovie.waiting_code)
    await message.answer(
        "🔢 Kino kodini yuboring (masalan: 1001). Bu kod orqali foydalanuvchilar qidiradi.",
        reply_markup=cancel_fsm_kb(),
    )


@router.message(AddMovie.waiting_code, F.text.regexp(r"^\d{1,16}$"))
async def add_movie_code(message: Message, state: FSMContext) -> None:
    code = message.text.strip()
    async with get_session() as session:
        existing = await get_movie_by_code(session, code)
    if existing:
        await message.answer(f"❌ Bu kod (<code>{code}</code>) band. Boshqa kod kiriting.", reply_markup=cancel_fsm_kb())
        return

    await state.update_data(code=code)
    await state.set_state(AddMovie.waiting_genre)
    await message.answer("🎭 Janrni yuboring (masalan: Jangari, Drama, Komediya).", reply_markup=cancel_fsm_kb())


@router.message(AddMovie.waiting_code)
async def add_movie_code_invalid(message: Message) -> None:
    await message.answer("❌ Kod faqat raqamlardan iborat bo'lishi kerak. Qaytadan kiriting.", reply_markup=cancel_fsm_kb())


@router.message(AddMovie.waiting_genre, F.text)
async def add_movie_genre(message: Message, state: FSMContext) -> None:
    await state.update_data(genre_name=message.text.strip())
    await state.set_state(AddMovie.waiting_year)
    await message.answer(
        "📅 Chiqarilgan yilini yuboring (masalan: 2024).",
        reply_markup=skip_or_cancel_kb("adm:skip_year"),
    )


@router.callback_query(AddMovie.waiting_year, F.data == "adm:skip_year")
async def add_movie_year_skip_cb(callback: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(year=None)
    await state.set_state(AddMovie.waiting_description)
    await callback.message.edit_text(
        "📝 Qisqacha tavsif yuboring.", reply_markup=skip_or_cancel_kb("adm:skip_description")
    )
    await callback.answer()


@router.message(AddMovie.waiting_year, F.text.regexp(r"^\d{4}$"))
async def add_movie_year(message: Message, state: FSMContext) -> None:
    await state.update_data(year=int(message.text.strip()))
    await state.set_state(AddMovie.waiting_description)
    await message.answer(
        "📝 Qisqacha tavsif yuboring.", reply_markup=skip_or_cancel_kb("adm:skip_description")
    )


@router.message(AddMovie.waiting_year)
async def add_movie_year_invalid(message: Message) -> None:
    await message.answer(
        "❌ Yil 4 xonali raqam bo'lishi kerak (masalan 2024).",
        reply_markup=skip_or_cancel_kb("adm:skip_year"),
    )


@router.callback_query(AddMovie.waiting_description, F.data == "adm:skip_description")
async def add_movie_desc_skip_cb(callback: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(description=None)
    await state.set_state(AddMovie.waiting_video)
    await callback.message.edit_text("🎥 Endi kinoning video faylini (1-qism) yuboring.", reply_markup=cancel_fsm_kb())
    await callback.answer()


@router.message(AddMovie.waiting_description, F.text)
async def add_movie_description(message: Message, state: FSMContext) -> None:
    await state.update_data(description=message.text.strip())
    await state.set_state(AddMovie.waiting_video)
    await message.answer("🎥 Endi kinoning video faylini (1-qism) yuboring.", reply_markup=cancel_fsm_kb())


@router.message(AddMovie.waiting_video, F.video)
async def add_movie_video(message: Message, state: FSMContext) -> None:
    data = await state.get_data()

    async with get_session() as session:
        genre = await get_or_create_genre(session, data["genre_name"])
        movie = Movie(
            code=data["code"],
            title=data["title"],
            description=data.get("description"),
            year=data.get("year"),
            poster_file_id=data["poster_file_id"],
            genre_id=genre.id,
        )
        session.add(movie)
        await session.commit()
        await session.refresh(movie)

        await add_episode(session, movie_id=movie.id, file_id=message.video.file_id, title="1-qism")
        # episodes ro'yxati caption uchun kerak (qism soni ko'rsatish uchun)
        await session.refresh(movie, attribute_names=["episodes"])

        await post_movie_to_channel(message.bot, movie, is_new_episode=False)

    await state.clear()
    await message.answer(
        f"✅ <b>{data['title']}</b> muvaffaqiyatli qo'shildi!\n"
        f"🔢 Kod: <code>{data['code']}</code>",
        reply_markup=admin_main_kb(),
    )


@router.message(AddMovie.waiting_video)
async def add_movie_video_invalid(message: Message) -> None:
    await message.answer("❌ Iltimos, video fayl yuboring.", reply_markup=cancel_fsm_kb())


# ===========================================================================
# QISM QO'SHISH — mavjud kinoga yangi qism (2-qism, 3-qism...) biriktirish
# ===========================================================================
async def _start_add_episode(target, state: FSMContext) -> None:
    await state.set_state(AddEpisode.waiting_code)
    text = "🔢 Qism qo'shmoqchi bo'lgan kinoning kodini yuboring."
    if isinstance(target, CallbackQuery):
        await target.message.edit_text(text, reply_markup=cancel_fsm_kb())
        await target.answer()
    else:
        await target.answer(text, reply_markup=cancel_fsm_kb())


@router.message(Command("addepisode"))
async def add_episode_cmd(message: Message, state: FSMContext) -> None:
    await _start_add_episode(message, state)


@router.callback_query(F.data == "adm:add_episode")
async def add_episode_cb(callback: CallbackQuery, state: FSMContext) -> None:
    await _start_add_episode(callback, state)


@router.message(AddEpisode.waiting_code, F.text.regexp(r"^\d{1,16}$"))
async def add_episode_code(message: Message, state: FSMContext) -> None:
    code = message.text.strip()
    async with get_session() as session:
        movie = await get_movie_by_code(session, code)

    if movie is None:
        await message.answer(
            f"❌ <code>{code}</code> kodli kino topilmadi. Qaytadan urinib ko'ring.",
            reply_markup=cancel_fsm_kb(),
        )
        return

    existing_parts = len(movie.episodes)
    await state.update_data(movie_id=movie.id, movie_title=movie.title, next_part=existing_parts + 1)
    await state.set_state(AddEpisode.waiting_video)
    await message.answer(
        f"🎬 <b>{movie.title}</b> topildi (hozir {existing_parts} ta qism bor).\n\n"
        f"🎥 Endi <b>{existing_parts + 1}-qism</b> uchun video faylni yuboring.",
        reply_markup=cancel_fsm_kb(),
    )


@router.message(AddEpisode.waiting_code)
async def add_episode_code_invalid(message: Message) -> None:
    await message.answer("❌ Kod faqat raqamlardan iborat. Qaytadan kiriting.", reply_markup=cancel_fsm_kb())


@router.message(AddEpisode.waiting_video, F.video)
async def add_episode_video(message: Message, state: FSMContext) -> None:
    await state.update_data(file_id=message.video.file_id)
    await state.set_state(AddEpisode.waiting_title)
    data = await state.get_data()
    await message.answer(
        f"📝 Bu qismga nom bering (masalan: \"{data['next_part']}-qism\" yoki \"Final\").",
        reply_markup=skip_or_cancel_kb("adm:skip_episode_title"),
    )


@router.message(AddEpisode.waiting_video)
async def add_episode_video_invalid(message: Message) -> None:
    await message.answer("❌ Iltimos, video fayl yuboring.", reply_markup=cancel_fsm_kb())


@router.callback_query(AddEpisode.waiting_title, F.data == "adm:skip_episode_title")
async def add_episode_title_skip_cb(callback: CallbackQuery, state: FSMContext) -> None:
    await _finalize_episode(callback, state, title=None)


@router.message(AddEpisode.waiting_title, F.text)
async def add_episode_title(message: Message, state: FSMContext) -> None:
    await _finalize_episode(message, state, title=message.text.strip())


async def _finalize_episode(target, state: FSMContext, title: str | None) -> None:
    data = await state.get_data()
    final_title = title or f"{data['next_part']}-qism"

    async with get_session() as session:
        await add_episode(session, movie_id=data["movie_id"], file_id=data["file_id"], title=final_title)

        movie = await get_movie_by_id(session, data["movie_id"])
        bot = target.bot if isinstance(target, CallbackQuery) else target.bot
        await post_movie_to_channel(bot, movie, is_new_episode=True)

    await state.clear()
    text = (
        f"✅ <b>{data['movie_title']}</b> uchun <b>{final_title}</b> muvaffaqiyatli qo'shildi!\n\n"
        f"Foydalanuvchilar endi kino kodini yuborganda barcha qismlarni ko'rishadi."
    )

    if isinstance(target, CallbackQuery):
        await target.message.edit_text(text, reply_markup=admin_main_kb())
        await target.answer()
    else:
        await target.answer(text, reply_markup=admin_main_kb())


# ===========================================================================
# Bekor qilish
# ===========================================================================
@router.message(Command("cancel"))
async def cancel_handler(message: Message, state: FSMContext) -> None:
    current_state = await state.get_state()
    if current_state is None:
        await message.answer("Bekor qilinadigan amal yo'q.")
        return
    await state.clear()
    await message.answer("❌ Amal bekor qilindi.", reply_markup=admin_main_kb())


@router.callback_query(F.data == "adm:cancel_fsm")
async def cancel_fsm_cb(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("❌ Amal bekor qilindi.", reply_markup=admin_main_kb())
    await callback.answer()
