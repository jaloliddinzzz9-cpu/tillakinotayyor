"""
ProKinoBot — Admin: Foydalanuvchilarni boshqarish, VIP, statistika.
"""
from datetime import datetime, timedelta

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from database.crud import (
    count_active_users,
    get_user_by_telegram_id,
    get_users_paginated,
    remove_user_vip,
    search_users,
    set_all_users_vip,
    set_user_vip,
    toggle_user_block,
)
from database.engine import get_session
from keyboards.admin_panel import (
    admin_main_kb,
    back_to_admin_main_kb,
    cancel_fsm_kb,
    user_detail_kb,
    users_list_kb,
    vip_duration_kb,
)
from states.admin_states import GiveVip, MassVip, UserSearch
from utils.filters import IsAdmin

router = Router(name="admin_users")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

PAGE_SIZE = 8


def _duration_to_until(days: int) -> datetime | None:
    return None if days == 0 else datetime.utcnow() + timedelta(days=days)


# ===========================================================================
# Foydalanuvchilar ro'yxati
# ===========================================================================
@router.callback_query(F.data.startswith("adm:users:"))
async def show_users_list(callback: CallbackQuery) -> None:
    page = int(callback.data.split(":")[2])
    async with get_session() as session:
        users, total = await get_users_paginated(session, page=page, page_size=PAGE_SIZE)

    total_pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
    text = f"👥 <b>Foydalanuvchilar</b> (jami: {total})"
    await callback.message.edit_text(text, reply_markup=users_list_kb(users, page, total_pages))
    await callback.answer()


@router.callback_query(F.data.startswith("adm:user_detail:"))
async def show_user_detail(callback: CallbackQuery) -> None:
    user_id = int(callback.data.split(":")[2])
    async with get_session() as session:
        from database.models import User

        user = await session.get(User, user_id)

    if user is None:
        await callback.answer("❌ Foydalanuvchi topilmadi", show_alert=True)
        return

    vip_line = f"💎 VIP: ✅ ({'muddatsiz' if user.vip_until is None else user.vip_until.strftime('%d.%m.%Y gacha')})" if user.is_vip else "💎 VIP: ❌"
    block_status = "Ha" if user.is_blocked else "Yo'q"
    text = (
        f"👤 <b>{user.full_name or '—'}</b>\n\n"
        f"🆔 ID: <code>{user.telegram_id}</code>\n"
        f"📛 Username: @{user.username or '—'}\n"
        f"{vip_line}\n"
        f"🚫 Bloklangan: {block_status}\n"
        f"📅 Ro'yxatdan o'tgan: {user.joined_at.strftime('%d.%m.%Y')}\n"
        f"🕐 Oxirgi faollik: {user.last_active_at.strftime('%d.%m.%Y %H:%M')}"
    )
    await callback.message.edit_text(text, reply_markup=user_detail_kb(user.id, user.is_blocked, user.is_vip))
    await callback.answer()


@router.callback_query(F.data.startswith("adm:toggle_block:"))
async def toggle_block_cb(callback: CallbackQuery) -> None:
    user_id = int(callback.data.split(":")[2])
    async with get_session() as session:
        user = await toggle_user_block(session, user_id)

    if user is None:
        await callback.answer("❌ Foydalanuvchi topilmadi", show_alert=True)
        return

    status = "bloklandi 🚫" if user.is_blocked else "blokdan chiqarildi ✅"
    await callback.answer(f"Foydalanuvchi {status}")
    await callback.message.edit_reply_markup(reply_markup=user_detail_kb(user.id, user.is_blocked, user.is_vip))


@router.callback_query(F.data.startswith("adm:remove_vip:"))
async def remove_vip_cb(callback: CallbackQuery) -> None:
    user_id = int(callback.data.split(":")[2])
    async with get_session() as session:
        user = await remove_user_vip(session, user_id)

    if user is None:
        await callback.answer("❌ Foydalanuvchi topilmadi", show_alert=True)
        return

    await callback.answer("✅ VIP olib tashlandi")
    await callback.message.edit_reply_markup(reply_markup=user_detail_kb(user.id, user.is_blocked, user.is_vip))


# ===========================================================================
# User qidirish
# ===========================================================================
@router.callback_query(F.data == "adm:user_search")
async def user_search_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserSearch.waiting_query)
    await callback.message.edit_text(
        "🔍 Foydalanuvchi ID, username yoki ismini yuboring.", reply_markup=cancel_fsm_kb()
    )
    await callback.answer()


@router.message(UserSearch.waiting_query, F.text)
async def user_search_process(message: Message, state: FSMContext) -> None:
    query = message.text.strip().lstrip("@")
    await state.clear()

    async with get_session() as session:
        users = await search_users(session, query)

    if not users:
        await message.answer(f"❌ \"{query}\" bo'yicha hech kim topilmadi.", reply_markup=admin_main_kb())
        return

    if len(users) == 1:
        user = users[0]
        vip_line = f"💎 VIP: ✅" if user.is_vip else "💎 VIP: ❌"
        block_status = "Ha" if user.is_blocked else "Yo'q"
        text = (
            f"👤 <b>{user.full_name or '—'}</b>\n\n"
            f"🆔 ID: <code>{user.telegram_id}</code>\n"
            f"📛 Username: @{user.username or '—'}\n"
            f"{vip_line}\n"
            f"🚫 Bloklangan: {block_status}"
        )
        await message.answer(text, reply_markup=user_detail_kb(user.id, user.is_blocked, user.is_vip))
        return

    await message.answer(
        f"🔍 {len(users)} ta natija topildi:",
        reply_markup=users_list_kb(users, page=0, total_pages=1),
    )


# ===========================================================================
# VIP berish (bitta foydalanuvchiga)
# ===========================================================================
@router.callback_query(F.data == "adm:give_vip")
async def give_vip_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(GiveVip.waiting_user_id)
    await callback.message.edit_text(
        "💎 VIP beriladigan foydalanuvchining Telegram ID'sini yuboring.", reply_markup=cancel_fsm_kb()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:give_vip_direct:"))
async def give_vip_direct(callback: CallbackQuery, state: FSMContext) -> None:
    """Foydalanuvchi tafsilotidan to'g'ridan-to'g'ri VIP berish."""
    user_id = int(callback.data.split(":")[2])
    await state.update_data(target_user_id=user_id)
    await callback.message.edit_text("💎 VIP muddatini tanlang:", reply_markup=vip_duration_kb("adm:vip_duration_direct"))
    await callback.answer()


@router.callback_query(F.data.startswith("adm:vip_duration_direct:"))
async def give_vip_direct_duration(callback: CallbackQuery, state: FSMContext) -> None:
    days = int(callback.data.split(":")[2])
    data = await state.get_data()
    await state.clear()

    async with get_session() as session:
        user = await set_user_vip(session, data["target_user_id"], _duration_to_until(days))

    if user is None:
        await callback.answer("❌ Foydalanuvchi topilmadi", show_alert=True)
        return

    await callback.answer("✅ VIP berildi")
    await callback.message.edit_text(
        f"✅ <b>{user.full_name or user.telegram_id}</b>ga VIP berildi.", reply_markup=admin_main_kb()
    )


@router.message(GiveVip.waiting_user_id, F.text.regexp(r"^\d+$"))
async def give_vip_user_id(message: Message, state: FSMContext) -> None:
    telegram_id = int(message.text.strip())
    async with get_session() as session:
        user = await get_user_by_telegram_id(session, telegram_id)

    if user is None:
        await message.answer(
            "❌ Bu ID'li foydalanuvchi botda topilmadi (avval botga /start bosishi kerak).",
            reply_markup=cancel_fsm_kb(),
        )
        return

    await state.update_data(target_user_id=user.id, target_name=user.full_name or str(telegram_id))
    await state.set_state(GiveVip.waiting_duration)
    await message.answer(f"💎 <b>{user.full_name or telegram_id}</b> — VIP muddatini tanlang:", reply_markup=vip_duration_kb("adm:vip_duration"))


@router.message(GiveVip.waiting_user_id)
async def give_vip_user_id_invalid(message: Message) -> None:
    await message.answer("❌ Telegram ID faqat raqamlardan iborat.", reply_markup=cancel_fsm_kb())


@router.callback_query(F.data.startswith("adm:vip_duration:"))
async def give_vip_duration(callback: CallbackQuery, state: FSMContext) -> None:
    days = int(callback.data.split(":")[2])
    data = await state.get_data()
    await state.clear()

    async with get_session() as session:
        await set_user_vip(session, data["target_user_id"], _duration_to_until(days))

    await callback.answer("✅ VIP berildi")
    await callback.message.edit_text(
        f"✅ <b>{data['target_name']}</b>ga VIP berildi.", reply_markup=admin_main_kb()
    )


# ===========================================================================
# Ommaviy VIP
# ===========================================================================
@router.callback_query(F.data == "adm:mass_vip")
async def mass_vip_start(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.message.edit_text(
        "🎁 <b>Ommaviy VIP</b>\n\nBarcha foydalanuvchilarga VIP beriladi. Muddatni tanlang:",
        reply_markup=vip_duration_kb("adm:mass_vip_duration"),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:mass_vip_duration:"))
async def mass_vip_duration(callback: CallbackQuery) -> None:
    days = int(callback.data.split(":")[2])
    async with get_session() as session:
        count = await set_all_users_vip(session, _duration_to_until(days))

    await callback.answer()
    await callback.message.edit_text(
        f"✅ {count} ta foydalanuvchiga VIP berildi.", reply_markup=admin_main_kb()
    )


# ===========================================================================
# Faol userlar
# ===========================================================================
@router.callback_query(F.data == "adm:active_users")
async def show_active_users(callback: CallbackQuery) -> None:
    async with get_session() as session:
        today = await count_active_users(session, datetime.utcnow() - timedelta(days=1))
        week = await count_active_users(session, datetime.utcnow() - timedelta(days=7))
        month = await count_active_users(session, datetime.utcnow() - timedelta(days=30))

    text = (
        "🟢 <b>Faol foydalanuvchilar</b>\n\n"
        f"📅 So'nggi 24 soat: {today}\n"
        f"📅 So'nggi 7 kun: {week}\n"
        f"📅 So'nggi 30 kun: {month}"
    )
    await callback.message.edit_text(text, reply_markup=back_to_admin_main_kb())
    await callback.answer()


# ===========================================================================
# Daromad hisobot (VIP statistikasi asosida)
# ===========================================================================
@router.callback_query(F.data == "adm:revenue")
async def show_revenue(callback: CallbackQuery) -> None:
    from database.crud import get_admin_stats

    async with get_session() as session:
        stats = await get_admin_stats(session)

    text = (
        "💰 <b>Daromad hisobot</b>\n\n"
        f"💎 Jami VIP foydalanuvchilar: {stats['vip_count']}\n\n"
        "⚠️ Eslatma: botda hozircha to'lov tizimi ulanmagan, shuning uchun bu yerda "
        "faqat VIP foydalanuvchilar soni ko'rsatilmoqda. To'lov tizimi ulansa, "
        "bu bo'lim haqiqiy tushum summasini ham ko'rsatadi."
    )
    await callback.message.edit_text(text, reply_markup=back_to_admin_main_kb())
    await callback.answer()
