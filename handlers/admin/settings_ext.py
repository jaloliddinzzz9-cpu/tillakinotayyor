"""
ProKinoBot — Admin: Kanal statistika, Export, Welcome Media/Matn, Sozlamalar, Texnik uzilish.
"""
import json

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from database.crud import (
    get_all_force_sub_channels,
    get_all_movies_for_export,
    get_setting,
    set_setting,
)
from database.engine import get_session
from keyboards.admin_panel import admin_main_kb, back_to_admin_main_kb, cancel_fsm_kb, maintenance_kb
from states.admin_states import WelcomeMedia, WelcomeText
from utils.filters import IsAdmin

router = Router(name="admin_settings_ext")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

# Bot sozlamalari uchun kalitlar
SETTING_WELCOME_TEXT = "welcome_text"
SETTING_WELCOME_MEDIA = "welcome_media_file_id"
SETTING_WELCOME_MEDIA_TYPE = "welcome_media_type"  # "photo" | "video"
SETTING_MAINTENANCE = "maintenance_mode"  # "1" yoki "0"


# ===========================================================================
# Kanal statistikasi
# ===========================================================================
@router.callback_query(F.data == "adm:channel_stats")
async def show_channel_stats(callback: CallbackQuery) -> None:
    async with get_session() as session:
        channels = await get_all_force_sub_channels(session)

    if not channels:
        await callback.message.edit_text(
            "📊 <b>Kanal statistika</b>\n\nHozircha kanal qo'shilmagan.", reply_markup=back_to_admin_main_kb()
        )
        await callback.answer()
        return

    lines = ["📊 <b>Kanal statistika</b>\n"]
    for ch in channels:
        try:
            count = await callback.bot.get_chat_member_count(ch.chat_id)
            lines.append(f"📢 {ch.title or ch.chat_id}: {count} a'zo")
        except Exception:
            lines.append(f"📢 {ch.title or ch.chat_id}: ❌ ma'lumot olinmadi (bot admin emasmi?)")

    await callback.message.edit_text("\n".join(lines), reply_markup=back_to_admin_main_kb())
    await callback.answer()


# ===========================================================================
# Export (barcha kinolar JSON formatda)
# ===========================================================================
@router.callback_query(F.data == "adm:export")
async def export_movies(callback: CallbackQuery) -> None:
    async with get_session() as session:
        movies = await get_all_movies_for_export(session)

    data = []
    for m in movies:
        data.append({
            "code": m.code,
            "title": m.title,
            "description": m.description,
            "year": m.year,
            "genre": m.genre.name if m.genre else None,
            "views_count": m.views_count,
            "is_published": m.is_published,
            "is_vip_only": m.is_vip_only,
            "episodes": [{"part_number": e.part_number, "title": e.title} for e in m.episodes],
        })

    json_bytes = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
    file = BufferedInputFile(json_bytes, filename="prokinobot_export.json")

    await callback.answer()
    await callback.message.answer_document(file, caption=f"📤 Eksport tayyor. Jami: {len(data)} ta kino.")


# ===========================================================================
# Welcome Media (/start xabariga qo'shiladigan rasm/video)
# ===========================================================================
@router.callback_query(F.data == "adm:welcome_media")
async def welcome_media_start(callback: CallbackQuery, state: FSMContext) -> None:
    from aiogram.types import InlineKeyboardButton
    from aiogram.utils.keyboard import InlineKeyboardBuilder

    async with get_session() as session:
        current = await get_setting(session, SETTING_WELCOME_MEDIA)

    status = "✅ O'rnatilgan" if current else "❌ O'rnatilmagan"
    await state.set_state(WelcomeMedia.waiting_media)

    builder = InlineKeyboardBuilder()
    if current:
        builder.row(InlineKeyboardButton(text="🗑 O'chirish", callback_data="adm:welcome_media_del"))
    builder.row(InlineKeyboardButton(text="❌ Bekor qilish", callback_data="adm:cancel_fsm"))

    await callback.message.edit_text(
        f"🖼 <b>Welcome Media</b>\n\nHozirgi holat: {status}\n\n"
        f"/start xabariga qo'shiladigan rasm yoki video yuboring.",
        reply_markup=builder.as_markup(),
    )
    await callback.answer()


@router.callback_query(F.data == "adm:welcome_media_del")
async def welcome_media_delete_cb(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    async with get_session() as session:
        await set_setting(session, SETTING_WELCOME_MEDIA, None)
        await set_setting(session, SETTING_WELCOME_MEDIA_TYPE, None)
    await callback.message.edit_text("✅ Welcome media o'chirildi.", reply_markup=admin_main_kb())
    await callback.answer()


@router.message(WelcomeMedia.waiting_media, F.photo)
async def welcome_media_photo(message: Message, state: FSMContext) -> None:
    await state.clear()
    async with get_session() as session:
        await set_setting(session, SETTING_WELCOME_MEDIA, message.photo[-1].file_id)
        await set_setting(session, SETTING_WELCOME_MEDIA_TYPE, "photo")
    await message.answer("✅ Welcome rasm o'rnatildi.", reply_markup=admin_main_kb())


@router.message(WelcomeMedia.waiting_media, F.video)
async def welcome_media_video(message: Message, state: FSMContext) -> None:
    await state.clear()
    async with get_session() as session:
        await set_setting(session, SETTING_WELCOME_MEDIA, message.video.file_id)
        await set_setting(session, SETTING_WELCOME_MEDIA_TYPE, "video")
    await message.answer("✅ Welcome video o'rnatildi.", reply_markup=admin_main_kb())


@router.message(WelcomeMedia.waiting_media, F.text)
async def welcome_media_invalid(message: Message) -> None:
    await message.answer("❌ Rasm yoki video yuboring.", reply_markup=cancel_fsm_kb())


# ===========================================================================
# Welcome Matn (/start matni)
# ===========================================================================
@router.callback_query(F.data == "adm:welcome_text")
async def welcome_text_start(callback: CallbackQuery, state: FSMContext) -> None:
    async with get_session() as session:
        current = await get_setting(session, SETTING_WELCOME_TEXT)

    current_display = current or "(standart matn ishlatilmoqda)"
    await state.set_state(WelcomeText.waiting_text)
    await callback.message.edit_text(
        f"💬 <b>Welcome Matn</b>\n\nHozirgi matn:\n{current_display}\n\n"
        f"Yangi matnni yuboring (standart matnga qaytarish uchun \"➡️ O'tkazib yuborish\").",
        reply_markup=cancel_fsm_kb(),
    )
    await callback.answer()


@router.message(WelcomeText.waiting_text, F.text)
async def welcome_text_save(message: Message, state: FSMContext) -> None:
    await state.clear()
    async with get_session() as session:
        await set_setting(session, SETTING_WELCOME_TEXT, message.text)
    await message.answer("✅ Welcome matn saqlandi.", reply_markup=admin_main_kb())


# ===========================================================================
# Sozlamalar (umumiy ko'rish)
# ===========================================================================
@router.callback_query(F.data == "adm:bot_settings")
async def show_bot_settings(callback: CallbackQuery) -> None:
    async with get_session() as session:
        welcome_text = await get_setting(session, SETTING_WELCOME_TEXT)
        welcome_media = await get_setting(session, SETTING_WELCOME_MEDIA)
        maintenance = await get_setting(session, SETTING_MAINTENANCE)

    welcome_text_status = "o'rnatilgan ✅" if welcome_text else "standart"
    welcome_media_status = "o'rnatilgan ✅" if welcome_media else "yo'q"
    maintenance_status = "YOQILGAN 🔴" if maintenance == "1" else "o'chirilgan 🟢"

    text = (
        "⚙️ <b>Bot sozlamalari</b>\n\n"
        f"💬 Welcome matn: {welcome_text_status}\n"
        f"🖼 Welcome media: {welcome_media_status}\n"
        f"🔧 Texnik uzilish: {maintenance_status}\n\n"
        f"Boshqa sozlamalarni bosh menyudan boshqarishingiz mumkin."
    )
    await callback.message.edit_text(text, reply_markup=back_to_admin_main_kb())
    await callback.answer()


# ===========================================================================
# Texnik uzilish (maintenance mode)
# ===========================================================================
@router.callback_query(F.data == "adm:maintenance")
async def maintenance_menu(callback: CallbackQuery) -> None:
    async with get_session() as session:
        current = await get_setting(session, SETTING_MAINTENANCE)

    is_on = current == "1"
    status = "🔴 YOQILGAN — foydalanuvchilar botdan foydalana olmaydi" if is_on else "🟢 O'chirilgan — bot normal ishlamoqda"
    await callback.message.edit_text(
        f"🔧 <b>Texnik uzilish</b>\n\nHolat: {status}", reply_markup=maintenance_kb(is_on)
    )
    await callback.answer()


@router.callback_query(F.data == "adm:maintenance_toggle")
async def maintenance_toggle(callback: CallbackQuery) -> None:
    async with get_session() as session:
        current = await get_setting(session, SETTING_MAINTENANCE)
        new_value = "0" if current == "1" else "1"
        await set_setting(session, SETTING_MAINTENANCE, new_value)

    is_on = new_value == "1"
    status = "🔴 YOQILGAN" if is_on else "🟢 O'chirilgan"
    await callback.answer(f"Texnik uzilish holati: {status}")

    status_full = "🔴 YOQILGAN — foydalanuvchilar botdan foydalana olmaydi" if is_on else "🟢 O'chirilgan — bot normal ishlamoqda"
    await callback.message.edit_text(
        f"🔧 <b>Texnik uzilish</b>\n\nHolat: {status_full}", reply_markup=maintenance_kb(is_on)
    )
