"""
ProKinoBot — Ma'lumotlar bazasi bilan ishlash funksiyalari (repository qatlami).
Handlerlar to'g'ridan-to'g'ri SQL yozmasligi uchun barcha so'rovlar shu yerda.
"""
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from database.models import (
    BotSetting,
    Comment,
    Episode,
    Favorite,
    ForceSubChannel,
    Genre,
    MessageTemplate,
    Movie,
    MovieRequest,
    Report,
    ScheduledBroadcast,
    User,
    ViewHistory,
    WatchLater,
)


# ---------------------------------------------------------------------------
# Foydalanuvchi
# ---------------------------------------------------------------------------
async def get_or_create_user(session: AsyncSession, telegram_id: int, username: str | None, full_name: str | None) -> User:
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(telegram_id=telegram_id, username=username, full_name=full_name)
        session.add(user)
        await session.commit()
        await session.refresh(user)
    else:
        user.last_active_at = datetime.utcnow()
        if username:
            user.username = username
        await session.commit()
    return user


async def count_users(session: AsyncSession) -> int:
    result = await session.execute(select(func.count(User.id)))
    return result.scalar_one()


# ---------------------------------------------------------------------------
# Kino (Movie) — qism (Episode) bilan birga
# ---------------------------------------------------------------------------
async def get_movie_by_code(session: AsyncSession, code: str) -> Movie | None:
    result = await session.execute(
        select(Movie)
        .options(selectinload(Movie.episodes), selectinload(Movie.genre))
        .where(Movie.code == code, Movie.is_published == True)  # noqa: E712
    )
    return result.scalar_one_or_none()


async def get_movie_by_id(session: AsyncSession, movie_id: int) -> Movie | None:
    result = await session.execute(
        select(Movie)
        .options(selectinload(Movie.episodes), selectinload(Movie.genre))
        .where(Movie.id == movie_id)
    )
    return result.scalar_one_or_none()


async def search_movies_by_title(session: AsyncSession, query: str, limit: int = 10) -> list[Movie]:
    result = await session.execute(
        select(Movie)
        .where(Movie.title.ilike(f"%{query}%"), Movie.is_published == True)  # noqa: E712
        .order_by(Movie.views_count.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_movies_paginated(
    session: AsyncSession,
    page: int,
    page_size: int,
    genre_id: int | None = None,
    year: int | None = None,
    order_by: str = "newest",  # newest | top | trending
) -> tuple[list[Movie], int]:
    """Katalog uchun: filtr + sahifalash. (kinolar, jami_son) qaytaradi."""
    base_query = select(Movie).where(Movie.is_published == True)  # noqa: E712
    count_query = select(func.count(Movie.id)).where(Movie.is_published == True)  # noqa: E712

    if genre_id:
        base_query = base_query.where(Movie.genre_id == genre_id)
        count_query = count_query.where(Movie.genre_id == genre_id)
    if year:
        base_query = base_query.where(Movie.year == year)
        count_query = count_query.where(Movie.year == year)

    if order_by == "top":
        base_query = base_query.order_by(Movie.views_count.desc())
    elif order_by == "trending":
        # Trending = so'nggi qo'shilganlar orasida eng ko'p ko'rilgan (oddiy yaqinlashish)
        base_query = base_query.order_by(Movie.views_count.desc(), Movie.created_at.desc())
    else:
        base_query = base_query.order_by(Movie.created_at.desc())

    base_query = base_query.offset(page * page_size).limit(page_size)

    movies = (await session.execute(base_query)).scalars().all()
    total = (await session.execute(count_query)).scalar_one()
    return list(movies), total


async def get_random_movie(session: AsyncSession) -> Movie | None:
    result = await session.execute(
        select(Movie)
        .options(selectinload(Movie.episodes), selectinload(Movie.genre))
        .where(Movie.is_published == True)  # noqa: E712
        .order_by(func.random())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def increment_views(session: AsyncSession, movie_id: int) -> None:
    await session.execute(update(Movie).where(Movie.id == movie_id).values(views_count=Movie.views_count + 1))
    await session.commit()


# ---------------------------------------------------------------------------
# Qism qo'shish — eski kinoga yangi qism biriktirish uchun
# ---------------------------------------------------------------------------
async def add_episode(session: AsyncSession, movie_id: int, file_id: str, title: str | None = None) -> Episode:
    """Mavjud kinoga navbatdagi qismni qo'shadi (part_number avtomatik hisoblanadi)."""
    result = await session.execute(select(func.max(Episode.part_number)).where(Episode.movie_id == movie_id))
    last_part = result.scalar_one_or_none() or 0

    episode = Episode(movie_id=movie_id, part_number=last_part + 1, file_id=file_id, title=title)
    session.add(episode)
    await session.commit()
    await session.refresh(episode)
    return episode


async def delete_movie(session: AsyncSession, movie_id: int) -> bool:
    movie = await session.get(Movie, movie_id)
    if movie is None:
        return False
    await session.delete(movie)
    await session.commit()
    return True


async def get_all_movies_for_admin(session: AsyncSession, page: int, page_size: int) -> tuple[list[Movie], int]:
    """Admin uchun: nashr qilingan-qilinmaganidan qat'i nazar barcha kinolar."""
    base_query = select(Movie).order_by(Movie.created_at.desc()).offset(page * page_size).limit(page_size)
    count_query = select(func.count(Movie.id))

    movies = (await session.execute(base_query)).scalars().all()
    total = (await session.execute(count_query)).scalar_one()
    return list(movies), total


# ---------------------------------------------------------------------------
# Sevimlilar
# ---------------------------------------------------------------------------
async def toggle_favorite(session: AsyncSession, user_id: int, movie_id: int) -> bool:
    """True = qo'shildi, False = olib tashlandi."""
    result = await session.execute(
        select(Favorite).where(Favorite.user_id == user_id, Favorite.movie_id == movie_id)
    )
    fav = result.scalar_one_or_none()
    if fav:
        await session.delete(fav)
        await session.commit()
        return False
    session.add(Favorite(user_id=user_id, movie_id=movie_id))
    await session.commit()
    return True


async def get_user_favorites(session: AsyncSession, user_id: int) -> list[Movie]:
    result = await session.execute(
        select(Movie).join(Favorite).where(Favorite.user_id == user_id).order_by(Favorite.added_at.desc())
    )
    return list(result.scalars().all())


# ---------------------------------------------------------------------------
# Keyinroq ko'rish (Watch Later)
# ---------------------------------------------------------------------------
async def toggle_watch_later(session: AsyncSession, user_id: int, movie_id: int) -> bool:
    """True = qo'shildi, False = olib tashlandi."""
    result = await session.execute(
        select(WatchLater).where(WatchLater.user_id == user_id, WatchLater.movie_id == movie_id)
    )
    item = result.scalar_one_or_none()
    if item:
        await session.delete(item)
        await session.commit()
        return False
    session.add(WatchLater(user_id=user_id, movie_id=movie_id))
    await session.commit()
    return True


async def is_in_watch_later(session: AsyncSession, user_id: int, movie_id: int) -> bool:
    result = await session.execute(
        select(WatchLater).where(WatchLater.user_id == user_id, WatchLater.movie_id == movie_id)
    )
    return result.scalar_one_or_none() is not None


async def get_user_watch_later(session: AsyncSession, user_id: int) -> list[Movie]:
    result = await session.execute(
        select(Movie).join(WatchLater).where(WatchLater.user_id == user_id).order_by(WatchLater.added_at.desc())
    )
    return list(result.scalars().all())


# ---------------------------------------------------------------------------
# Tarix
# ---------------------------------------------------------------------------
async def add_history(session: AsyncSession, user_id: int, movie_id: int, episode_id: int | None = None) -> None:
    session.add(ViewHistory(user_id=user_id, movie_id=movie_id, episode_id=episode_id))
    await session.commit()


# ---------------------------------------------------------------------------
# Janrlar
# ---------------------------------------------------------------------------
async def get_all_genres(session: AsyncSession) -> list[Genre]:
    result = await session.execute(select(Genre).order_by(Genre.name))
    return list(result.scalars().all())


async def get_genres_with_movies(session: AsyncSession) -> list[Genre]:
    """Faqat kamida bitta nashr qilingan kinosi bor janrlarni qaytaradi (filtr tugmalari uchun)."""
    result = await session.execute(
        select(Genre)
        .join(Movie, Movie.genre_id == Genre.id)
        .where(Movie.is_published == True)  # noqa: E712
        .group_by(Genre.id)
        .order_by(Genre.name)
    )
    return list(result.scalars().all())


async def get_all_years(session: AsyncSession) -> list[int]:
    """Mavjud kinolarning yillari (tushib ketmaslik uchun None'lar chiqarib tashlanadi)."""
    result = await session.execute(
        select(Movie.year)
        .where(Movie.is_published == True, Movie.year.is_not(None))  # noqa: E712
        .distinct()
        .order_by(Movie.year.desc())
    )
    return [row[0] for row in result.all()]


async def get_or_create_genre(session: AsyncSession, name: str) -> Genre:
    result = await session.execute(select(Genre).where(Genre.name == name))
    genre = result.scalar_one_or_none()
    if genre is None:
        genre = Genre(name=name)
        session.add(genre)
        await session.commit()
        await session.refresh(genre)
    return genre


# ---------------------------------------------------------------------------
# Majburiy obuna kanallari
# ---------------------------------------------------------------------------
async def get_all_force_sub_channels(session: AsyncSession) -> list[ForceSubChannel]:
    result = await session.execute(select(ForceSubChannel).order_by(ForceSubChannel.added_at))
    return list(result.scalars().all())


async def add_force_sub_channel(
    session: AsyncSession, chat_id: str, title: str | None = None, invite_link: str | None = None
) -> ForceSubChannel | None:
    """chat_id allaqachon mavjud bo'lsa None qaytaradi."""
    result = await session.execute(select(ForceSubChannel).where(ForceSubChannel.chat_id == chat_id))
    if result.scalar_one_or_none() is not None:
        return None

    channel = ForceSubChannel(chat_id=chat_id, title=title, invite_link=invite_link)
    session.add(channel)
    await session.commit()
    await session.refresh(channel)
    return channel


async def remove_force_sub_channel(session: AsyncSession, channel_id: int) -> bool:
    result = await session.execute(select(ForceSubChannel).where(ForceSubChannel.id == channel_id))
    channel = result.scalar_one_or_none()
    if channel is None:
        return False
    await session.delete(channel)
    await session.commit()
    return True


async def get_force_sub_channel_by_id(session: AsyncSession, channel_id: int) -> ForceSubChannel | None:
    result = await session.execute(select(ForceSubChannel).where(ForceSubChannel.id == channel_id))
    return result.scalar_one_or_none()


# ---------------------------------------------------------------------------
# Statistika (admin panel uchun)
# ---------------------------------------------------------------------------
async def get_admin_stats(session: AsyncSession) -> dict:
    users_count = (await session.execute(select(func.count(User.id)))).scalar_one()
    movies_count = (await session.execute(select(func.count(Movie.id)))).scalar_one()
    episodes_count = (await session.execute(select(func.count(Episode.id)))).scalar_one()
    total_views = (await session.execute(select(func.coalesce(func.sum(Movie.views_count), 0)))).scalar_one()
    vip_count = (await session.execute(select(func.count(User.id)).where(User.is_vip == True))).scalar_one()  # noqa: E712

    top_movie_result = await session.execute(
        select(Movie).where(Movie.is_published == True).order_by(Movie.views_count.desc()).limit(1)  # noqa: E712
    )
    top_movie = top_movie_result.scalar_one_or_none()

    return {
        "users_count": users_count,
        "movies_count": movies_count,
        "episodes_count": episodes_count,
        "total_views": total_views,
        "vip_count": vip_count,
        "top_movie": top_movie,
    }


# ---------------------------------------------------------------------------
# Kino tahrirlash
# ---------------------------------------------------------------------------
async def update_movie_field(session: AsyncSession, movie_id: int, field: str, value) -> Movie | None:
    """Bitta maydonni yangilaydi (title, description, year, poster_file_id, genre_id, is_published, is_vip_only)."""
    movie = await session.get(Movie, movie_id)
    if movie is None:
        return None
    setattr(movie, field, value)
    await session.commit()
    await session.refresh(movie)
    return movie


async def toggle_movie_published(session: AsyncSession, movie_id: int) -> Movie | None:
    movie = await session.get(Movie, movie_id)
    if movie is None:
        return None
    movie.is_published = not movie.is_published
    await session.commit()
    await session.refresh(movie)
    return movie


async def clone_movie(session: AsyncSession, movie_id: int, new_code: str) -> Movie | None:
    """Mavjud kinoning nusxasini yaratadi (qismlarsiz, yangi kod bilan) — andoza sifatida tezkor yangi kino qo'shish uchun."""
    original = await get_movie_by_id(session, movie_id)
    if original is None:
        return None

    existing = await get_movie_by_code(session, new_code)
    if existing is not None:
        return None

    clone = Movie(
        code=new_code,
        title=f"{original.title} (nusxa)",
        description=original.description,
        year=original.year,
        poster_file_id=original.poster_file_id,
        genre_id=original.genre_id,
        is_vip_only=original.is_vip_only,
    )
    session.add(clone)
    await session.commit()
    await session.refresh(clone)
    return clone


async def get_movie_analytics(session: AsyncSession, movie_id: int) -> dict:
    movie = await get_movie_by_id(session, movie_id)
    if movie is None:
        return {}

    fav_count = (await session.execute(select(func.count(Favorite.id)).where(Favorite.movie_id == movie_id))).scalar_one()
    wl_count = (await session.execute(select(func.count(WatchLater.id)).where(WatchLater.movie_id == movie_id))).scalar_one()
    comment_count = (await session.execute(select(func.count(Comment.id)).where(Comment.movie_id == movie_id))).scalar_one()
    history_count = (await session.execute(select(func.count(ViewHistory.id)).where(ViewHistory.movie_id == movie_id))).scalar_one()

    return {
        "movie": movie,
        "views_count": movie.views_count,
        "favorites_count": fav_count,
        "watch_later_count": wl_count,
        "comments_count": comment_count,
        "watch_events": history_count,
    }


# ---------------------------------------------------------------------------
# Foydalanuvchilar (admin uchun ro'yxat, qidirish, VIP)
# ---------------------------------------------------------------------------
async def get_users_paginated(session: AsyncSession, page: int, page_size: int) -> tuple[list[User], int]:
    base_query = select(User).order_by(User.joined_at.desc()).offset(page * page_size).limit(page_size)
    count_query = select(func.count(User.id))
    users = (await session.execute(base_query)).scalars().all()
    total = (await session.execute(count_query)).scalar_one()
    return list(users), total


async def search_users(session: AsyncSession, query: str) -> list[User]:
    """Telegram ID, username yoki ism bo'yicha qidiradi."""
    from sqlalchemy import or_

    filters = [User.username.ilike(f"%{query}%"), User.full_name.ilike(f"%{query}%")]
    if query.lstrip("-").isdigit():
        filters.append(User.telegram_id == int(query))

    result = await session.execute(select(User).where(or_(*filters)).limit(15))
    return list(result.scalars().all())


async def get_user_by_telegram_id(session: AsyncSession, telegram_id: int) -> User | None:
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    return result.scalar_one_or_none()


async def set_user_vip(session: AsyncSession, user_id: int, until: datetime | None) -> User | None:
    """until=None bo'lsa — muddatsiz VIP. VIP olib tashlash uchun is_vip=False qiling (alohida funksiya)."""
    user = await session.get(User, user_id)
    if user is None:
        return None
    user.is_vip = True
    user.vip_until = until
    await session.commit()
    await session.refresh(user)
    return user


async def remove_user_vip(session: AsyncSession, user_id: int) -> User | None:
    user = await session.get(User, user_id)
    if user is None:
        return None
    user.is_vip = False
    user.vip_until = None
    await session.commit()
    await session.refresh(user)
    return user


async def set_all_users_vip(session: AsyncSession, until: datetime | None) -> int:
    """Ommaviy VIP — barcha foydalanuvchilarga VIP beradi. Yangilangan foydalanuvchilar sonini qaytaradi."""
    result = await session.execute(
        update(User).values(is_vip=True, vip_until=until)
    )
    await session.commit()
    return result.rowcount or 0


async def count_active_users(session: AsyncSession, since: datetime) -> int:
    result = await session.execute(select(func.count(User.id)).where(User.last_active_at >= since))
    return result.scalar_one()


async def toggle_user_block(session: AsyncSession, user_id: int) -> User | None:
    user = await session.get(User, user_id)
    if user is None:
        return None
    user.is_blocked = not user.is_blocked
    await session.commit()
    await session.refresh(user)
    return user


async def get_all_user_telegram_ids(session: AsyncSession, only_active: bool = False) -> list[int]:
    """Broadcast uchun barcha foydalanuvchi ID'lari."""
    query = select(User.telegram_id).where(User.is_blocked == False)  # noqa: E712
    result = await session.execute(query)
    return [row[0] for row in result.all()]


# ---------------------------------------------------------------------------
# Buyurtmalar (foydalanuvchi so'ragan kinolar)
# ---------------------------------------------------------------------------
async def create_movie_request(session: AsyncSession, user_id: int, text: str) -> MovieRequest:
    req = MovieRequest(user_id=user_id, text=text)
    session.add(req)
    await session.commit()
    await session.refresh(req)
    return req


async def get_movie_requests(session: AsyncSession, status: str = "new", page: int = 0, page_size: int = 8) -> tuple[list[MovieRequest], int]:
    base_query = (
        select(MovieRequest)
        .where(MovieRequest.status == status)
        .order_by(MovieRequest.created_at.desc())
        .offset(page * page_size)
        .limit(page_size)
    )
    count_query = select(func.count(MovieRequest.id)).where(MovieRequest.status == status)
    items = (await session.execute(base_query)).scalars().all()
    total = (await session.execute(count_query)).scalar_one()
    return list(items), total


async def update_request_status(session: AsyncSession, request_id: int, status: str) -> MovieRequest | None:
    req = await session.get(MovieRequest, request_id)
    if req is None:
        return None
    req.status = status
    await session.commit()
    await session.refresh(req)
    return req


# ---------------------------------------------------------------------------
# Izohlar
# ---------------------------------------------------------------------------
async def add_comment(session: AsyncSession, movie_id: int, user_id: int, text: str) -> Comment:
    comment = Comment(movie_id=movie_id, user_id=user_id, text=text)
    session.add(comment)
    await session.commit()
    await session.refresh(comment)
    return comment


async def get_movie_comments(session: AsyncSession, movie_id: int, limit: int = 20) -> list[Comment]:
    result = await session.execute(
        select(Comment)
        .options(selectinload(Comment.user))
        .where(Comment.movie_id == movie_id, Comment.is_hidden == False)  # noqa: E712
        .order_by(Comment.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_all_comments_for_admin(session: AsyncSession, page: int, page_size: int) -> tuple[list[Comment], int]:
    base_query = (
        select(Comment)
        .options(selectinload(Comment.user), selectinload(Comment.movie))
        .order_by(Comment.created_at.desc())
        .offset(page * page_size)
        .limit(page_size)
    )
    count_query = select(func.count(Comment.id))
    items = (await session.execute(base_query)).scalars().all()
    total = (await session.execute(count_query)).scalar_one()
    return list(items), total


async def toggle_comment_hidden(session: AsyncSession, comment_id: int) -> Comment | None:
    comment = await session.get(Comment, comment_id)
    if comment is None:
        return None
    comment.is_hidden = not comment.is_hidden
    await session.commit()
    await session.refresh(comment)
    return comment


async def delete_comment(session: AsyncSession, comment_id: int) -> bool:
    comment = await session.get(Comment, comment_id)
    if comment is None:
        return False
    await session.delete(comment)
    await session.commit()
    return True


# ---------------------------------------------------------------------------
# Xabar shablonlari
# ---------------------------------------------------------------------------
async def get_all_templates(session: AsyncSession) -> list[MessageTemplate]:
    result = await session.execute(select(MessageTemplate).order_by(MessageTemplate.created_at.desc()))
    return list(result.scalars().all())


async def add_template(session: AsyncSession, name: str, text: str) -> MessageTemplate:
    template = MessageTemplate(name=name, text=text)
    session.add(template)
    await session.commit()
    await session.refresh(template)
    return template


async def get_template_by_id(session: AsyncSession, template_id: int) -> MessageTemplate | None:
    return await session.get(MessageTemplate, template_id)


async def delete_template(session: AsyncSession, template_id: int) -> bool:
    template = await session.get(MessageTemplate, template_id)
    if template is None:
        return False
    await session.delete(template)
    await session.commit()
    return True


# ---------------------------------------------------------------------------
# Rejalashtirilgan xabarlar
# ---------------------------------------------------------------------------
async def add_scheduled_broadcast(session: AsyncSession, text: str, send_at: datetime) -> ScheduledBroadcast:
    item = ScheduledBroadcast(text=text, send_at=send_at)
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return item


async def get_pending_broadcasts(session: AsyncSession) -> list[ScheduledBroadcast]:
    result = await session.execute(
        select(ScheduledBroadcast)
        .where(ScheduledBroadcast.is_sent == False)  # noqa: E712
        .order_by(ScheduledBroadcast.send_at)
    )
    return list(result.scalars().all())


async def get_due_broadcasts(session: AsyncSession, now: datetime) -> list[ScheduledBroadcast]:
    result = await session.execute(
        select(ScheduledBroadcast).where(
            ScheduledBroadcast.is_sent == False, ScheduledBroadcast.send_at <= now  # noqa: E712
        )
    )
    return list(result.scalars().all())


async def mark_broadcast_sent(session: AsyncSession, broadcast_id: int) -> None:
    broadcast = await session.get(ScheduledBroadcast, broadcast_id)
    if broadcast:
        broadcast.is_sent = True
        await session.commit()


async def delete_scheduled_broadcast(session: AsyncSession, broadcast_id: int) -> bool:
    item = await session.get(ScheduledBroadcast, broadcast_id)
    if item is None:
        return False
    await session.delete(item)
    await session.commit()
    return True


# ---------------------------------------------------------------------------
# Shikoyatlar
# ---------------------------------------------------------------------------
async def create_report(session: AsyncSession, user_id: int, text: str, movie_id: int | None = None) -> Report:
    report = Report(user_id=user_id, text=text, movie_id=movie_id)
    session.add(report)
    await session.commit()
    await session.refresh(report)
    return report


async def get_reports(session: AsyncSession, status: str = "new", page: int = 0, page_size: int = 8) -> tuple[list[Report], int]:
    base_query = (
        select(Report)
        .where(Report.status == status)
        .order_by(Report.created_at.desc())
        .offset(page * page_size)
        .limit(page_size)
    )
    count_query = select(func.count(Report.id)).where(Report.status == status)
    items = (await session.execute(base_query)).scalars().all()
    total = (await session.execute(count_query)).scalar_one()
    return list(items), total


async def resolve_report(session: AsyncSession, report_id: int) -> Report | None:
    report = await session.get(Report, report_id)
    if report is None:
        return None
    report.status = "resolved"
    await session.commit()
    await session.refresh(report)
    return report


# ---------------------------------------------------------------------------
# Bot sozlamalari (key-value)
# ---------------------------------------------------------------------------
async def get_setting(session: AsyncSession, key: str) -> str | None:
    setting = await session.get(BotSetting, key)
    return setting.value if setting else None


async def set_setting(session: AsyncSession, key: str, value: str | None) -> None:
    setting = await session.get(BotSetting, key)
    if setting is None:
        setting = BotSetting(key=key, value=value)
        session.add(setting)
    else:
        setting.value = value
    await session.commit()


# ---------------------------------------------------------------------------
# Eksport (admin uchun JSON formatda barcha kinolar)
# ---------------------------------------------------------------------------
async def get_all_movies_for_export(session: AsyncSession) -> list[Movie]:
    result = await session.execute(
        select(Movie).options(selectinload(Movie.episodes), selectinload(Movie.genre)).order_by(Movie.id)
    )
    return list(result.scalars().all())


# ---------------------------------------------------------------------------
# Kanal statistikasi (har bir majburiy obuna kanali bo'yicha a'zolar soni)
# ---------------------------------------------------------------------------
# Eslatma: kanal a'zolari sonini olish uchun Bot.get_chat_member_count() ishlatiladi,
# bu yerda DB darajasida funksiya kerak emas — handler ichida to'g'ridan-to'g'ri bot orqali so'raladi.
