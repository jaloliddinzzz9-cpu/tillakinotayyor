"""
ProKinoBot — Admin panel: bosh menyu, majburiy obuna kanallari, kinolar ro'yxati,
kino o'chirish, statistika. Hammasi tugmalar orqali ishlaydi.

Oqim:
  /admin -> bosh menyu (6 ta bo'lim tugmasi)
  -> "📢 Majburiy obuna kanallari" -> ro'yxat (har birida ❌ O'chirish)
     -> "➕ Kanal qo'shish" -> chat_id -> nom -> havola -> saqlanadi
     -> "❌ O'chirish" -> tasdiqlash -> o'chiriladi
  -> "📋 Kinolar ro'yxati" -> sahifalangan ro'yxat -> kino tafsiloti -> o'chirish
  -> "🗑 Kino o'chirish" -> kod so'raladi -> tasdiqlash -> o'chiriladi
  -> "📊 Statistika" -> umumiy raqamlar
"""
from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from database.crud import (
    add_force_sub_channel,
    delete_movie,
    get_admin_stats,
    get_all_force_sub_channels,
    get_all_movies_for_admin,
    get_force_sub_channel_by_id,
    get_movie_by_code,
    get_movie_by_id,
    remove_force_sub_channel,
)
from database.engine import get_session
from keyboards.admin_panel import (
    admin_main_kb,
    admin_movie_detail_kb,
    admin_movies_list_kb,
    back_to_admin_main_kb,
    cancel_fsm_kb,
    confirm_delete_movie_kb,
    force_sub_admin_list_kb,
    fs_confirm_delete_kb,
    skip_or_cancel_kb,
)
from states.admin_states import AddForceSubChannel, DeleteMovie
from utils.filters import IsAdmin

router = Router(name="admin_panel")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

PAGE_SIZE = 8


# ---------------------------------------------------------------------------
# Bosh menyu
# ---------------------------------------------------------------------------
@router.message(Command("admin"))
async def admin_start(message: Message) -> None:
    await message.answer("⚙️ <b>Admin panel</b>\n\nKerakli bo'limni tanlang:", reply_markup=admin_main_kb())


@router.callback_query(F.data == "adm:main")
async def admin_main_cb(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("⚙️ <b>Admin panel</b>\n\nKerakli bo'limni tanlang:", reply_markup=admin_main_kb())
    await callback.answer()


@router.callback_query(F.data == "noop")
async def noop_cb(callback: CallbackQuery) -> None:
    await callback.answer()


# ---------------------------------------------------------------------------
# Statistika
# ---------------------------------------------------------------------------
@router.callback_query(F.data == "adm:stats")
async def show_stats(callback: CallbackQuery) -> None:
    async with get_session() as session:
        stats = await get_admin_stats(session)

    top_movie_line = (
        f"🏆 Eng ko'p ko'rilgan: {stats['top_movie'].title} ({stats['top_movie'].views_count} ko'rish)"
        if stats["top_movie"]
        else "🏆 Eng ko'p ko'rilgan: —"
    )

    text = (
        "📊 <b>Statistika</b>\n\n"
        f"👥 Foydalanuvchilar: {stats['users_count']}\n"
        f"💎 VIP foydalanuvchilar: {stats['vip_count']}\n"
        f"🎬 Kinolar soni: {stats['movies_count']}\n"
        f"📺 Qismlar soni: {stats['episodes_count']}\n"
        f"👁 Jami ko'rishlar: {stats['total_views']}\n\n"
        f"{top_movie_line}"
    )
    await callback.message.edit_text(text, reply_markup=back_to_admin_main_kb())
    await callback.answer()


# ---------------------------------------------------------------------------
# Kinolar ro'yxati (ko'rish + o'chirish)
# ---------------------------------------------------------------------------
@router.callback_query(F.data.startswith("adm:movies_list:"))
async def show_movies_list(callback: CallbackQuery) -> None:
    page = int(callback.data.split(":")[2])

    async with get_session() as session:
        movies, total = await get_all_movies_for_admin(session, page=page, page_size=PAGE_SIZE)

    total_pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
    text = "📋 <b>Kinolar ro'yxati</b>" if movies else "📋 <b>Kinolar ro'yxati</b>\n\nHozircha kino qo'shilmagan."

    await callback.message.edit_text(text, reply_markup=admin_movies_list_kb(movies, page, total_pages))
    await callback.answer()


@router.callback_query(F.data.startswith("adm:movie_detail:"))
async def show_movie_detail(callback: CallbackQuery) -> None:
    movie_id = int(callback.data.split(":")[2])

    async with get_session() as session:
        movie = await get_movie_by_id(session, movie_id)

    if movie is None:
        await callback.answer("❌ Kino topilmadi", show_alert=True)
        return

    genre_name = movie.genre.name if movie.genre else "—"
    text = (
        f"🎬 <b>{movie.title}</b>\n\n"
        f"🔢 Kod: <code>{movie.code}</code>\n"
        f"🎭 Janr: {genre_name}\n"
        f"📅 Yil: {movie.year or '—'}\n"
        f"📺 Qismlar soni: {len(movie.episodes)}\n"
        f"👁 Ko'rishlar: {movie.views_count}\n"
    )
    await callback.message.edit_text(text, reply_markup=admin_movie_detail_kb(movie.id))
    await callback.answer()


@router.callback_query(F.data.startswith("adm:del_movie_confirm:"))
async def confirm_delete_from_detail(callback: CallbackQuery) -> None:
    movie_id = int(callback.data.split(":")[2])

    async with get_session() as session:
        movie = await get_movie_by_id(session, movie_id)

    if movie is None:
        await callback.answer("❌ Kino topilmadi", show_alert=True)
        return

    await callback.message.edit_text(
        f"⚠️ <b>{movie.title}</b> ({movie.code}) ni butunlay o'chirmoqchimisiz?\n\n"
        f"Bu amalni qaytarib bo'lmaydi — barcha qismlar ham o'chadi.",
        reply_markup=confirm_delete_movie_kb(movie_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:del_movie_final:"))
async def delete_movie_final(callback: CallbackQuery) -> None:
    movie_id = int(callback.data.split(":")[2])

    async with get_session() as session:
        removed = await delete_movie(session, movie_id)

    if removed:
        await callback.answer("✅ Kino o'chirildi", show_alert=True)
    else:
        await callback.answer("❌ Kino topilmadi", show_alert=True)

    await show_movies_list_redirect(callback)


async def show_movies_list_redirect(callback: CallbackQuery) -> None:
    async with get_session() as session:
        movies, total = await get_all_movies_for_admin(session, page=0, page_size=PAGE_SIZE)

    total_pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
    text = "📋 <b>Kinolar ro'yxati</b>" if movies else "📋 <b>Kinolar ro'yxati</b>\n\nHozircha kino qo'shilmagan."
    await callback.message.edit_text(text, reply_markup=admin_movies_list_kb(movies, 0, total_pages))


# ---------------------------------------------------------------------------
# Kod orqali tezkor kino o'chirish ("🗑 Kino o'chirish" tugmasi)
# ---------------------------------------------------------------------------
@router.callback_query(F.data == "adm:delete_movie")
async def delete_movie_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(DeleteMovie.waiting_code)
    await callback.message.edit_text(
        "🔢 O'chirmoqchi bo'lgan kinoning kodini yuboring.", reply_markup=cancel_fsm_kb()
    )
    await callback.answer()


@router.message(DeleteMovie.waiting_code, F.text.regexp(r"^\d{1,16}$"))
async def delete_movie_code(message: Message, state: FSMContext) -> None:
    code = message.text.strip()
    async with get_session() as session:
        movie = await get_movie_by_code(session, code)

    if movie is None:
        await message.answer(f"❌ <code>{code}</code> kodli kino topilmadi. Qaytadan urinib ko'ring.", reply_markup=cancel_fsm_kb())
        return

    await state.clear()
    await message.answer(
        f"⚠️ <b>{movie.title}</b> ({movie.code}) ni butunlay o'chirmoqchimisiz?\n\n"
        f"Bu amalni qaytarib bo'lmaydi — barcha qismlar ham o'chadi.",
        reply_markup=confirm_delete_movie_kb(movie.id),
    )


@router.message(DeleteMovie.waiting_code)
async def delete_movie_code_invalid(message: Message) -> None:
    await message.answer("❌ Kod faqat raqamlardan iborat. Qaytadan kiriting.", reply_markup=cancel_fsm_kb())


# ---------------------------------------------------------------------------
# Majburiy obuna kanallari ro'yxati
# ---------------------------------------------------------------------------
@router.callback_query(F.data == "adm:force_sub")
async def show_force_sub_list(callback: CallbackQuery) -> None:
    async with get_session() as session:
        channels = await get_all_force_sub_channels(session)

    if channels:
        text = "📢 <b>Majburiy obuna kanallari</b>\n\nFoydalanuvchilar botdan foydalanishdan oldin shu kanallarga obuna bo'lishi shart."
    else:
        text = "📢 <b>Majburiy obuna kanallari</b>\n\nHozircha kanal qo'shilmagan."

    await callback.message.edit_text(text, reply_markup=force_sub_admin_list_kb(channels))
    await callback.answer()


# ---------------------------------------------------------------------------
# Kanal qo'shish (FSM)
# ---------------------------------------------------------------------------
@router.callback_query(F.data == "adm:fs_add")
async def add_channel_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AddForceSubChannel.waiting_chat_id)
    await callback.message.edit_text(
        "📢 Kanal ID yoki username'ini yuboring.\n\n"
        "Masalan: <code>@mychannel</code> yoki <code>-1001234567890</code>\n\n"
        "⚠️ <b>Bot shu kanalda admin bo'lishi shart</b> (obunani tekshira olishi uchun).",
        reply_markup=cancel_fsm_kb(),
    )
    await callback.answer()


@router.message(AddForceSubChannel.waiting_chat_id, F.text)
async def add_channel_chat_id(message: Message, state: FSMContext) -> None:
    chat_id = message.text.strip()

    try:
        chat = await message.bot.get_chat(chat_id)
        member = await message.bot.get_chat_member(chat_id, message.bot.id)
        if member.status not in {"administrator", "creator"}:
            await message.answer(
                "❌ Bot bu kanalda admin emas. Avval botni kanalga admin qilib qo'shing, keyin qaytadan urinib ko'ring.",
                reply_markup=cancel_fsm_kb(),
            )
            return
    except Exception:
        await message.answer(
            "❌ Bu kanalni topa olmadim yoki bot u yerda yo'q.\nKanal ID/username'ini tekshirib qaytadan yuboring.",
            reply_markup=cancel_fsm_kb(),
        )
        return

    await state.update_data(chat_id=chat_id, default_title=chat.title)
    await state.set_state(AddForceSubChannel.waiting_title)
    await message.answer(
        f"✅ Kanal topildi: <b>{chat.title}</b>\n\n📝 Ko'rsatish uchun nom yuboring.",
        reply_markup=skip_or_cancel_kb("adm:fs_skip_title"),
    )


@router.callback_query(AddForceSubChannel.waiting_title, F.data == "adm:fs_skip_title")
async def add_channel_title_skip_cb(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    await state.update_data(title=data["default_title"])
    await callback.answer()
    await _ask_invite_link(callback.message, state)


@router.message(AddForceSubChannel.waiting_title, F.text)
async def add_channel_title(message: Message, state: FSMContext) -> None:
    await state.update_data(title=message.text.strip())
    await _ask_invite_link(message, state)


async def _ask_invite_link(message: Message, state: FSMContext) -> None:
    await state.set_state(AddForceSubChannel.waiting_invite_link)
    await message.answer(
        "🔗 Kanalga obuna bo'lish havolasini yuboring (masalan https://t.me/mychannel).\n\n"
        "Agar kanal public bo'lsa, username asosida avtomatik yasash uchun \"O'tkazib yuborish\"ni bosing.",
        reply_markup=skip_or_cancel_kb("adm:fs_skip_link"),
    )


@router.callback_query(AddForceSubChannel.waiting_invite_link, F.data == "adm:fs_skip_link")
async def add_channel_link_skip_cb(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await _finalize_channel(callback.message, state, invite_link=None)


@router.message(AddForceSubChannel.waiting_invite_link, F.text)
async def add_channel_link(message: Message, state: FSMContext) -> None:
    await _finalize_channel(message, state, invite_link=message.text.strip())


async def _finalize_channel(message: Message, state: FSMContext, invite_link: str | None) -> None:
    data = await state.get_data()

    async with get_session() as session:
        channel = await add_force_sub_channel(
            session, chat_id=data["chat_id"], title=data["title"], invite_link=invite_link
        )

    await state.clear()

    if channel is None:
        await message.answer("❌ Bu kanal allaqachon ro'yxatda bor.", reply_markup=back_to_admin_main_kb())
        return

    await message.answer(
        f"✅ <b>{data['title']}</b> majburiy obuna ro'yxatiga qo'shildi.",
        reply_markup=back_to_admin_main_kb(),
    )


# ---------------------------------------------------------------------------
# Kanal o'chirish
# ---------------------------------------------------------------------------
@router.callback_query(F.data.startswith("adm:fs_del:"))
async def confirm_delete_channel(callback: CallbackQuery) -> None:
    channel_id = int(callback.data.split(":")[2])

    async with get_session() as session:
        channel = await get_force_sub_channel_by_id(session, channel_id)

    if channel is None:
        await callback.answer("❌ Kanal topilmadi", show_alert=True)
        return

    title = channel.title or channel.chat_id
    await callback.message.edit_text(
        f"⚠️ <b>{title}</b> ni majburiy obuna ro'yxatidan o'chirmoqchimisiz?",
        reply_markup=fs_confirm_delete_kb(channel_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:fs_del_confirm:"))
async def delete_channel(callback: CallbackQuery) -> None:
    channel_id = int(callback.data.split(":")[2])

    async with get_session() as session:
        removed = await remove_force_sub_channel(session, channel_id)
        channels = await get_all_force_sub_channels(session)

    if removed:
        await callback.answer("✅ Kanal o'chirildi")
    else:
        await callback.answer("❌ Kanal topilmadi", show_alert=True)

    text = (
        "📢 <b>Majburiy obuna kanallari</b>\n\nFoydalanuvchilar botdan foydalanishdan oldin shu kanallarga obuna bo'lishi shart."
        if channels
        else "📢 <b>Majburiy obuna kanallari</b>\n\nHozircha kanal qo'shilmagan."
    )
    await callback.message.edit_text(text, reply_markup=force_sub_admin_list_kb(channels))
