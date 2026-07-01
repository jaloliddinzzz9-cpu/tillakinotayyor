"""
ProKinoBot — Admin: Buyurtmalar, Izohlar, Shikoyatlar (moderatsiya bo'limi).
"""
from aiogram import F, Router
from aiogram.types import CallbackQuery

from database.crud import (
    delete_comment,
    get_all_comments_for_admin,
    get_movie_requests,
    get_reports,
    resolve_report,
    toggle_comment_hidden,
    update_request_status,
)
from database.engine import get_session
from keyboards.admin_panel import (
    back_to_admin_main_kb,
    comment_item_kb,
    pagination_only_kb,
    report_item_kb,
    request_item_kb,
)
from utils.filters import IsAdmin

router = Router(name="admin_moderation")
router.callback_query.filter(IsAdmin())

PAGE_SIZE = 5


# ===========================================================================
# Buyurtmalar (foydalanuvchi so'ragan kinolar)
# ===========================================================================
@router.callback_query(F.data.startswith("adm:requests:"))
async def show_requests(callback: CallbackQuery) -> None:
    page = int(callback.data.split(":")[2])
    async with get_session() as session:
        requests, total = await get_movie_requests(session, status="new", page=page, page_size=PAGE_SIZE)

    if not requests:
        await callback.message.edit_text("📋 <b>Buyurtmalar</b>\n\nHozircha yangi so'rov yo'q.", reply_markup=back_to_admin_main_kb())
        await callback.answer()
        return

    total_pages = (total + PAGE_SIZE - 1) // PAGE_SIZE

    # Har bir so'rovni alohida xabar sifatida ko'rsatamiz (tugmalar bilan)
    header = f"📋 <b>Buyurtmalar</b> (jami: {total})"
    await callback.message.edit_text(header, reply_markup=pagination_only_kb("adm:requests", page, total_pages))

    for req in requests:
        text = f"👤 ID: <code>{req.user_id}</code>\n📝 {req.text}\n🕐 {req.created_at.strftime('%d.%m.%Y %H:%M')}"
        await callback.message.answer(text, reply_markup=request_item_kb(req.id, page))

    await callback.answer()


@router.callback_query(F.data.startswith("adm:req_done:"))
async def request_mark_done(callback: CallbackQuery) -> None:
    _, _, req_id_str, page_str = callback.data.split(":")
    async with get_session() as session:
        await update_request_status(session, int(req_id_str), "done")

    await callback.answer("✅ Bajarilgan deb belgilandi")
    await callback.message.delete()


@router.callback_query(F.data.startswith("adm:req_reject:"))
async def request_mark_rejected(callback: CallbackQuery) -> None:
    _, _, req_id_str, page_str = callback.data.split(":")
    async with get_session() as session:
        await update_request_status(session, int(req_id_str), "rejected")

    await callback.answer("❌ Rad etildi")
    await callback.message.delete()


# ===========================================================================
# Izohlar (moderatsiya)
# ===========================================================================
@router.callback_query(F.data.startswith("adm:comments:"))
async def show_comments(callback: CallbackQuery) -> None:
    page = int(callback.data.split(":")[2])
    async with get_session() as session:
        comments, total = await get_all_comments_for_admin(session, page=page, page_size=PAGE_SIZE)

    if not comments:
        await callback.message.edit_text("💬 <b>Izohlar</b>\n\nHozircha izoh yo'q.", reply_markup=back_to_admin_main_kb())
        await callback.answer()
        return

    total_pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
    header = f"💬 <b>Izohlar</b> (jami: {total})"
    await callback.message.edit_text(header, reply_markup=pagination_only_kb("adm:comments", page, total_pages))

    for c in comments:
        movie_title = c.movie.title if c.movie else "—"
        user_name = c.user.full_name if c.user else "—"
        status = " (yashirilgan)" if c.is_hidden else ""
        text = f"🎬 {movie_title}\n👤 {user_name}\n💬 {c.text}{status}"
        await callback.message.answer(text, reply_markup=comment_item_kb(c.id, c.is_hidden, page))

    await callback.answer()


@router.callback_query(F.data.startswith("adm:comment_hide:"))
async def comment_toggle_hide(callback: CallbackQuery) -> None:
    _, _, comment_id_str, page_str = callback.data.split(":")
    async with get_session() as session:
        comment = await toggle_comment_hidden(session, int(comment_id_str))

    if comment is None:
        await callback.answer("❌ Izoh topilmadi", show_alert=True)
        return

    status = "yashirildi 🙈" if comment.is_hidden else "ko'rsatildi 👁"
    await callback.answer(f"Izoh {status}")
    await callback.message.edit_reply_markup(reply_markup=comment_item_kb(comment.id, comment.is_hidden, int(page_str)))


@router.callback_query(F.data.startswith("adm:comment_del:"))
async def comment_delete(callback: CallbackQuery) -> None:
    _, _, comment_id_str, page_str = callback.data.split(":")
    async with get_session() as session:
        removed = await delete_comment(session, int(comment_id_str))

    if removed:
        await callback.answer("✅ Izoh o'chirildi")
        await callback.message.delete()
    else:
        await callback.answer("❌ Izoh topilmadi", show_alert=True)


# ===========================================================================
# Shikoyatlar
# ===========================================================================
@router.callback_query(F.data.startswith("adm:reports:"))
async def show_reports(callback: CallbackQuery) -> None:
    page = int(callback.data.split(":")[2])
    async with get_session() as session:
        reports, total = await get_reports(session, status="new", page=page, page_size=PAGE_SIZE)

    if not reports:
        await callback.message.edit_text("⚠️ <b>Shikoyatlar</b>\n\nHozircha yangi shikoyat yo'q.", reply_markup=back_to_admin_main_kb())
        await callback.answer()
        return

    total_pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
    header = f"⚠️ <b>Shikoyatlar</b> (jami: {total})"
    await callback.message.edit_text(header, reply_markup=pagination_only_kb("adm:reports", page, total_pages))

    for r in reports:
        movie_line = f"🎬 Kino ID: {r.movie_id}\n" if r.movie_id else ""
        text = f"👤 ID: <code>{r.user_id}</code>\n{movie_line}⚠️ {r.text}\n🕐 {r.created_at.strftime('%d.%m.%Y %H:%M')}"
        await callback.message.answer(text, reply_markup=report_item_kb(r.id, page))

    await callback.answer()


@router.callback_query(F.data.startswith("adm:report_resolve:"))
async def report_mark_resolved(callback: CallbackQuery) -> None:
    _, _, report_id_str, page_str = callback.data.split(":")
    async with get_session() as session:
        await resolve_report(session, int(report_id_str))

    await callback.answer("✅ Hal qilindi deb belgilandi")
    await callback.message.delete()
