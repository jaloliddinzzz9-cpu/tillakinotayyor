"""
ProKinoBot — Admin: Broadcast (ommaviy xabar), Xabar shablonlari, Rejalashtirilgan xabarlar.
"""
import asyncio
import logging
from datetime import datetime

from aiogram import F, Router
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from database.crud import (
    add_scheduled_broadcast,
    add_template,
    delete_scheduled_broadcast,
    delete_template,
    get_all_templates,
    get_all_user_telegram_ids,
    get_pending_broadcasts,
    get_template_by_id,
)
from database.engine import get_session
from keyboards.admin_panel import (
    admin_main_kb,
    broadcast_confirm_kb,
    cancel_fsm_kb,
    scheduled_list_kb,
    templates_list_kb,
)
from states.admin_states import AddTemplate, Broadcast, ScheduleBroadcast
from utils.filters import IsAdmin

router = Router(name="admin_broadcast")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

logger = logging.getLogger(__name__)


# ===========================================================================
# Broadcast (darhol yuborish)
# ===========================================================================
@router.callback_query(F.data == "adm:broadcast")
async def broadcast_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(Broadcast.waiting_text)
    await callback.message.edit_text(
        "📣 Barcha foydalanuvchilarga yuboriladigan xabar matnini kiriting.", reply_markup=cancel_fsm_kb()
    )
    await callback.answer()


@router.message(Broadcast.waiting_text, F.text)
async def broadcast_text(message: Message, state: FSMContext) -> None:
    await state.update_data(text=message.text)
    await state.set_state(Broadcast.waiting_confirm)
    await message.answer(
        f"📣 <b>Quyidagi xabar barcha foydalanuvchilarga yuboriladi:</b>\n\n{message.text}",
        reply_markup=broadcast_confirm_kb(),
    )


@router.callback_query(Broadcast.waiting_confirm, F.data == "adm:broadcast_send")
async def broadcast_send(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    await state.clear()
    await callback.answer()
    await callback.message.edit_text("⏳ Yuborilmoqda...")

    await _send_broadcast_to_all(callback.bot, data["text"], callback.message)


async def _send_broadcast_to_all(bot, text: str, status_message: Message) -> None:
    async with get_session() as session:
        user_ids = await get_all_user_telegram_ids(session)

    sent, failed = 0, 0
    for uid in user_ids:
        try:
            await bot.send_message(chat_id=uid, text=text)
            sent += 1
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after)
            try:
                await bot.send_message(chat_id=uid, text=text)
                sent += 1
            except Exception:
                failed += 1
        except TelegramForbiddenError:
            failed += 1
        except Exception as e:
            logger.warning(f"Broadcast xatosi ({uid}): {e}")
            failed += 1
        await asyncio.sleep(0.05)  # Telegram flood-limit'ga tushmaslik uchun

    await status_message.edit_text(
        f"✅ Broadcast yakunlandi.\n\n📤 Yuborildi: {sent}\n❌ Yuborilmadi: {failed}",
        reply_markup=admin_main_kb(),
    )


# ===========================================================================
# Xabar shablonlari
# ===========================================================================
@router.callback_query(F.data == "adm:templates")
async def show_templates(callback: CallbackQuery) -> None:
    async with get_session() as session:
        templates = await get_all_templates(session)

    text = "📝 <b>Xabar shablonlari</b>" if templates else "📝 <b>Xabar shablonlari</b>\n\nHozircha shablon yo'q."
    await callback.message.edit_text(text, reply_markup=templates_list_kb(templates))
    await callback.answer()


@router.callback_query(F.data == "adm:template_add")
async def template_add_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AddTemplate.waiting_name)
    await callback.message.edit_text("📝 Shablon nomini kiriting (masalan: \"Yangi kino e'loni\").", reply_markup=cancel_fsm_kb())
    await callback.answer()


@router.message(AddTemplate.waiting_name, F.text)
async def template_add_name(message: Message, state: FSMContext) -> None:
    await state.update_data(name=message.text.strip())
    await state.set_state(AddTemplate.waiting_text)
    await message.answer("📝 Endi shablon matnini kiriting.", reply_markup=cancel_fsm_kb())


@router.message(AddTemplate.waiting_text, F.text)
async def template_add_text(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    await state.clear()

    async with get_session() as session:
        await add_template(session, name=data["name"], text=message.text)

    await message.answer(f"✅ \"{data['name']}\" shabloni saqlandi.", reply_markup=admin_main_kb())


@router.callback_query(F.data.startswith("adm:template_use:"))
async def template_use(callback: CallbackQuery, state: FSMContext) -> None:
    template_id = int(callback.data.split(":")[2])
    async with get_session() as session:
        template = await get_template_by_id(session, template_id)

    if template is None:
        await callback.answer("❌ Shablon topilmadi", show_alert=True)
        return

    await state.update_data(text=template.text)
    await state.set_state(Broadcast.waiting_confirm)
    await callback.message.edit_text(
        f"📣 <b>Quyidagi shablon barcha foydalanuvchilarga yuboriladi:</b>\n\n{template.text}",
        reply_markup=broadcast_confirm_kb(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm:template_del:"))
async def template_delete(callback: CallbackQuery) -> None:
    template_id = int(callback.data.split(":")[2])
    async with get_session() as session:
        removed = await delete_template(session, template_id)
        templates = await get_all_templates(session)

    if removed:
        await callback.answer("✅ Shablon o'chirildi")
    else:
        await callback.answer("❌ Shablon topilmadi", show_alert=True)

    text = "📝 <b>Xabar shablonlari</b>" if templates else "📝 <b>Xabar shablonlari</b>\n\nHozircha shablon yo'q."
    await callback.message.edit_text(text, reply_markup=templates_list_kb(templates))


# ===========================================================================
# Rejalashtirilgan xabarlar
# ===========================================================================
@router.callback_query(F.data == "adm:scheduled")
async def show_scheduled(callback: CallbackQuery) -> None:
    async with get_session() as session:
        items = await get_pending_broadcasts(session)

    text = "⏰ <b>Rejalashtirilgan xabarlar</b>" if items else "⏰ <b>Rejalashtirilgan xabarlar</b>\n\nHozircha reja yo'q."
    await callback.message.edit_text(text, reply_markup=scheduled_list_kb(items))
    await callback.answer()


@router.callback_query(F.data == "adm:schedule_add")
async def schedule_add_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ScheduleBroadcast.waiting_text)
    await callback.message.edit_text("⏰ Yuboriladigan xabar matnini kiriting.", reply_markup=cancel_fsm_kb())
    await callback.answer()


@router.message(ScheduleBroadcast.waiting_text, F.text)
async def schedule_add_text(message: Message, state: FSMContext) -> None:
    await state.update_data(text=message.text)
    await state.set_state(ScheduleBroadcast.waiting_datetime)
    await message.answer(
        "📅 Yuborish sanasi va vaqtini kiriting.\n\nFormat: <code>YYYY-MM-DD HH:MM</code>\nMasalan: <code>2026-07-15 18:00</code>",
        reply_markup=cancel_fsm_kb(),
    )


@router.message(ScheduleBroadcast.waiting_datetime, F.text)
async def schedule_add_datetime(message: Message, state: FSMContext) -> None:
    raw = message.text.strip()
    try:
        send_at = datetime.strptime(raw, "%Y-%m-%d %H:%M")
    except ValueError:
        await message.answer(
            "❌ Format noto'g'ri. Masalan: <code>2026-07-15 18:00</code>", reply_markup=cancel_fsm_kb()
        )
        return

    if send_at <= datetime.utcnow():
        await message.answer("❌ Kelajakdagi sana kiriting.", reply_markup=cancel_fsm_kb())
        return

    data = await state.get_data()
    await state.clear()

    async with get_session() as session:
        await add_scheduled_broadcast(session, text=data["text"], send_at=send_at)

    await message.answer(
        f"✅ Xabar {send_at.strftime('%d.%m.%Y %H:%M')} sanasiga rejalashtirildi.", reply_markup=admin_main_kb()
    )


@router.callback_query(F.data.startswith("adm:sched_del:"))
async def schedule_delete(callback: CallbackQuery) -> None:
    item_id = int(callback.data.split(":")[2])
    async with get_session() as session:
        removed = await delete_scheduled_broadcast(session, item_id)
        items = await get_pending_broadcasts(session)

    if removed:
        await callback.answer("✅ O'chirildi")
    else:
        await callback.answer("❌ Topilmadi", show_alert=True)

    text = "⏰ <b>Rejalashtirilgan xabarlar</b>" if items else "⏰ <b>Rejalashtirilgan xabarlar</b>\n\nHozircha reja yo'q."
    await callback.message.edit_text(text, reply_markup=scheduled_list_kb(items))
