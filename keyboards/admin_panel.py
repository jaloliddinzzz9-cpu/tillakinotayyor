"""
ProKinoBot — Admin panel uchun barcha inline klaviaturalar.
Bosh menyu (/admin) va uning barcha bo'limlari shu yerda.
"""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database.models import ForceSubChannel, Movie


# ---------------------------------------------------------------------------
# Bosh menyu — skrinshotdagi to'liq admin panel (OMDb/OpenRouter'siz)
# ---------------------------------------------------------------------------
def admin_main_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    rows = [
        [("🎬 Kino qo'shish", "adm:add_movie"), ("✏️ Tahrirlash", "adm:edit_movie_start")],
        [("🗑 O'chirish", "adm:delete_movie"), ("🔎 Kino topish", "adm:find_movie")],
        [("📋 Buyurtmalar", "adm:requests:0"), ("💬 Izohlar", "adm:comments:0")],
        [("👥 Foydalanuvchilar", "adm:users:0"), ("🔍 User qidirish", "adm:user_search")],
        [("💎 VIP berish", "adm:give_vip"), ("🎁 Ommaviy VIP", "adm:mass_vip")],
        [("🟢 Faol userlar", "adm:active_users"), ("💰 Daromad hisobot", "adm:revenue")],
        [("📺 Qism qo'shish", "adm:add_episode"), ("🧬 Kino klonlash", "adm:clone_movie")],
        [("📈 Kino analitik", "adm:movie_analytics"), ("📤 Export", "adm:export")],
        [("📣 Broadcast", "adm:broadcast"), ("📝 Xabar shablonlari", "adm:templates")],
        [("📢 Kanallar", "adm:force_sub"), ("📊 Kanal statistika", "adm:channel_stats")],
        [("📊 Statistika", "adm:stats"), ("⏰ Rejalashtirilgan", "adm:scheduled")],
        [("⚠️ Shikoyatlar", "adm:reports:0"), ("🖼 Welcome Media", "adm:welcome_media")],
        [("💬 Welcome Matn", "adm:welcome_text"), ("⚙️ Sozlamalar", "adm:bot_settings")],
        [("🔧 Texnik uzilish", "adm:maintenance")],
    ]
    for row in rows:
        builder.row(*[InlineKeyboardButton(text=t, callback_data=cb) for t, cb in row])
    return builder.as_markup()


def back_to_admin_main_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="◀️ Admin panelga qaytish", callback_data="adm:main"))
    return builder.as_markup()


def cancel_fsm_kb() -> InlineKeyboardMarkup:
    """FSM jarayoni davomida (kino qo'shish, qism qo'shish va h.k.) bekor qilish tugmasi."""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="❌ Bekor qilish", callback_data="adm:cancel_fsm"))
    return builder.as_markup()


def skip_or_cancel_kb(skip_callback: str) -> InlineKeyboardMarkup:
    """FSM bosqichida o'tkazib yuborish + bekor qilish tugmalari."""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="➡️ O'tkazib yuborish", callback_data=skip_callback))
    builder.row(InlineKeyboardButton(text="❌ Bekor qilish", callback_data="adm:cancel_fsm"))
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Kinolar ro'yxati (admin uchun, tahrirlash/o'chirish maqsadida)
# ---------------------------------------------------------------------------
def admin_movies_list_kb(movies: list[Movie], page: int, total_pages: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for m in movies:
        status = "✅" if m.is_published else "🔒"
        builder.row(
            InlineKeyboardButton(
                text=f"{status} {m.title} ({m.code})", callback_data=f"adm:movie_detail:{m.id}"
            )
        )

    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"adm:movies_list:{page - 1}"))
    nav_row.append(InlineKeyboardButton(text=f"{page + 1}/{max(total_pages, 1)}", callback_data="noop"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"adm:movies_list:{page + 1}"))
    if nav_row:
        builder.row(*nav_row)

    builder.row(InlineKeyboardButton(text="◀️ Admin panelga qaytish", callback_data="adm:main"))
    return builder.as_markup()


def admin_movie_detail_kb(movie_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✏️ Tahrirlash", callback_data=f"adm:edit_movie:{movie_id}"))
    builder.row(InlineKeyboardButton(text="📈 Analitika", callback_data=f"adm:analytics:{movie_id}"))
    builder.row(InlineKeyboardButton(text="🗑 Ushbu kinoni o'chirish", callback_data=f"adm:del_movie_confirm:{movie_id}"))
    builder.row(InlineKeyboardButton(text="◀️ Ro'yxatga qaytish", callback_data="adm:movies_list:0"))
    return builder.as_markup()


def confirm_delete_movie_kb(movie_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Ha, o'chirish", callback_data=f"adm:del_movie_final:{movie_id}"),
        InlineKeyboardButton(text="◀️ Bekor qilish", callback_data=f"adm:movie_detail:{movie_id}"),
    )
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Majburiy obuna kanallari
# ---------------------------------------------------------------------------
def force_sub_admin_list_kb(channels: list[ForceSubChannel]) -> InlineKeyboardMarkup:
    """Har bir kanal qatorida nomi + o'chirish (❌) tugmasi, pastda 'Qo'shish'."""
    builder = InlineKeyboardBuilder()
    for ch in channels:
        title = ch.title or ch.chat_id
        builder.row(
            InlineKeyboardButton(text=f"📢 {title}", callback_data="noop"),
            InlineKeyboardButton(text="❌ O'chirish", callback_data=f"adm:fs_del:{ch.id}"),
        )
    builder.row(InlineKeyboardButton(text="➕ Kanal qo'shish", callback_data="adm:fs_add"))
    builder.row(InlineKeyboardButton(text="◀️ Admin panelga qaytish", callback_data="adm:main"))
    return builder.as_markup()


def fs_confirm_delete_kb(channel_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Ha, o'chirish", callback_data=f"adm:fs_del_confirm:{channel_id}"),
        InlineKeyboardButton(text="◀️ Bekor qilish", callback_data="adm:force_sub"),
    )
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Kino tahrirlash — maydon tanlash
# ---------------------------------------------------------------------------
def edit_movie_fields_kb(movie_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    fields = [
        ("📝 Nomi", "title"),
        ("📖 Tavsifi", "description"),
        ("📅 Yili", "year"),
        ("🖼 Posteri", "poster_file_id"),
        ("🎭 Janri", "genre_id"),
    ]
    for label, field in fields:
        builder.row(InlineKeyboardButton(text=label, callback_data=f"adm:edit_field:{movie_id}:{field}"))
    publish_label = "🔓 Nashr holatini almashtirish"
    builder.row(InlineKeyboardButton(text=publish_label, callback_data=f"adm:toggle_published:{movie_id}"))
    vip_label = "💎 VIP-only holatini almashtirish"
    builder.row(InlineKeyboardButton(text=vip_label, callback_data=f"adm:toggle_vip_only:{movie_id}"))
    builder.row(InlineKeyboardButton(text="◀️ Admin panelga qaytish", callback_data="adm:main"))
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Buyurtmalar
# ---------------------------------------------------------------------------
def request_item_kb(request_id: int, page: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Bajarildi", callback_data=f"adm:req_done:{request_id}:{page}"),
        InlineKeyboardButton(text="❌ Rad etish", callback_data=f"adm:req_reject:{request_id}:{page}"),
    )
    return builder.as_markup()


def pagination_only_kb(prefix: str, page: int, total_pages: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"{prefix}:{page - 1}"))
    nav_row.append(InlineKeyboardButton(text=f"{page + 1}/{max(total_pages, 1)}", callback_data="noop"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"{prefix}:{page + 1}"))
    if nav_row:
        builder.row(*nav_row)
    builder.row(InlineKeyboardButton(text="◀️ Admin panelga qaytish", callback_data="adm:main"))
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Izohlar (moderatsiya)
# ---------------------------------------------------------------------------
def comment_item_kb(comment_id: int, is_hidden: bool, page: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    hide_label = "👁 Ko'rsatish" if is_hidden else "🙈 Yashirish"
    builder.row(
        InlineKeyboardButton(text=hide_label, callback_data=f"adm:comment_hide:{comment_id}:{page}"),
        InlineKeyboardButton(text="🗑 O'chirish", callback_data=f"adm:comment_del:{comment_id}:{page}"),
    )
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Foydalanuvchilar ro'yxati
# ---------------------------------------------------------------------------
def users_list_kb(users: list, page: int, total_pages: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for u in users:
        label = f"{'🚫' if u.is_blocked else '👤'} {u.full_name or u.username or u.telegram_id}"
        if u.is_vip:
            label = "💎 " + label
        builder.row(InlineKeyboardButton(text=label, callback_data=f"adm:user_detail:{u.id}"))

    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"adm:users:{page - 1}"))
    nav_row.append(InlineKeyboardButton(text=f"{page + 1}/{max(total_pages, 1)}", callback_data="noop"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"adm:users:{page + 1}"))
    if nav_row:
        builder.row(*nav_row)
    builder.row(InlineKeyboardButton(text="◀️ Admin panelga qaytish", callback_data="adm:main"))
    return builder.as_markup()


def user_detail_kb(user_id: int, is_blocked: bool, is_vip: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    block_label = "✅ Blokdan chiqarish" if is_blocked else "🚫 Bloklash"
    builder.row(InlineKeyboardButton(text=block_label, callback_data=f"adm:toggle_block:{user_id}"))
    if is_vip:
        builder.row(InlineKeyboardButton(text="💎 VIP'ni olib tashlash", callback_data=f"adm:remove_vip:{user_id}"))
    else:
        builder.row(InlineKeyboardButton(text="💎 VIP berish", callback_data=f"adm:give_vip_direct:{user_id}"))
    builder.row(InlineKeyboardButton(text="◀️ Ro'yxatga qaytish", callback_data="adm:users:0"))
    return builder.as_markup()


def vip_duration_kb(callback_prefix: str) -> InlineKeyboardMarkup:
    """VIP muddatini tanlash: 7/30/90 kun yoki muddatsiz."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="7 kun", callback_data=f"{callback_prefix}:7"),
        InlineKeyboardButton(text="30 kun", callback_data=f"{callback_prefix}:30"),
    )
    builder.row(
        InlineKeyboardButton(text="90 kun", callback_data=f"{callback_prefix}:90"),
        InlineKeyboardButton(text="♾ Muddatsiz", callback_data=f"{callback_prefix}:0"),
    )
    builder.row(InlineKeyboardButton(text="❌ Bekor qilish", callback_data="adm:cancel_fsm"))
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Broadcast
# ---------------------------------------------------------------------------
def broadcast_confirm_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Yuborish", callback_data="adm:broadcast_send"),
        InlineKeyboardButton(text="❌ Bekor qilish", callback_data="adm:cancel_fsm"),
    )
    return builder.as_markup()


def templates_list_kb(templates: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for t in templates:
        builder.row(
            InlineKeyboardButton(text=f"📝 {t.name}", callback_data=f"adm:template_use:{t.id}"),
            InlineKeyboardButton(text="🗑", callback_data=f"adm:template_del:{t.id}"),
        )
    builder.row(InlineKeyboardButton(text="➕ Yangi shablon", callback_data="adm:template_add"))
    builder.row(InlineKeyboardButton(text="◀️ Admin panelga qaytish", callback_data="adm:main"))
    return builder.as_markup()


def scheduled_list_kb(items: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for s in items:
        date_str = s.send_at.strftime("%d.%m %H:%M")
        builder.row(
            InlineKeyboardButton(text=f"⏰ {date_str}", callback_data="noop"),
            InlineKeyboardButton(text="🗑", callback_data=f"adm:sched_del:{s.id}"),
        )
    builder.row(InlineKeyboardButton(text="➕ Yangi rejalashtirish", callback_data="adm:schedule_add"))
    builder.row(InlineKeyboardButton(text="◀️ Admin panelga qaytish", callback_data="adm:main"))
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Shikoyatlar
# ---------------------------------------------------------------------------
def report_item_kb(report_id: int, page: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✅ Hal qilindi", callback_data=f"adm:report_resolve:{report_id}:{page}"))
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Texnik uzilish (maintenance mode)
# ---------------------------------------------------------------------------
def maintenance_kb(is_on: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    label = "🟢 O'chirish (botni yoqish)" if is_on else "🔴 Yoqish (botni vaqtincha to'xtatish)"
    builder.row(InlineKeyboardButton(text=label, callback_data="adm:maintenance_toggle"))
    builder.row(InlineKeyboardButton(text="◀️ Admin panelga qaytish", callback_data="adm:main"))
    return builder.as_markup()
