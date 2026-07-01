"""
ProKinoBot — Ma'lumotlar bazasi modellari (SQLAlchemy ORM, async).

Asosiy g'oya:
    Movie (kino kartochkasi) <-- 1:N --> Episode (qism/fayl)

Bitta Movie bir nechta Episode'ga ega bo'lishi mumkin. Agar foydalanuvchi kino
kodini kiritsa va shu kinoning faqat 1 ta qismi bo'lsa — to'g'ridan-to'g'ri
video yuboriladi. Agar bir nechta qism bo'lsa — qismlar ro'yxati chiqadi.

Admin istalgan vaqtda mavjud Movie'ga yangi Episode qo'sha oladi — bu eski
kinoga "2-qism chiqdi" degan holatni tabiiy qo'llab-quvvatlaydi.
"""
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(AsyncAttrs, DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# Majburiy obuna kanallari
# ---------------------------------------------------------------------------
class ForceSubChannel(Base):
    __tablename__ = "force_sub_channels"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    chat_id: Mapped[str] = mapped_column(String(64), unique=True)  # @username yoki -100... ID
    title: Mapped[str | None] = mapped_column(String(128), nullable=True)  # ko'rsatish uchun nom
    invite_link: Mapped[str | None] = mapped_column(String(256), nullable=True)  # "Obuna bo'lish" tugmasi uchun
    added_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# Foydalanuvchi
# ---------------------------------------------------------------------------
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    full_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    language: Mapped[str] = mapped_column(String(8), default="uz")  # uz / ru / en

    is_vip: Mapped[bool] = mapped_column(Boolean, default=False)
    vip_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False)

    joined_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_active_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    favorites: Mapped[list["Favorite"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    watch_later: Mapped[list["WatchLater"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    history: Mapped[list["ViewHistory"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    comments: Mapped[list["Comment"]] = relationship(back_populates="user", cascade="all, delete-orphan")


# ---------------------------------------------------------------------------
# Janr (Genre)
# ---------------------------------------------------------------------------
class Genre(Base):
    __tablename__ = "genres"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), unique=True)

    movies: Mapped[list["Movie"]] = relationship(back_populates="genre")


# ---------------------------------------------------------------------------
# Kino kartochkasi
# ---------------------------------------------------------------------------
class Movie(Base):
    __tablename__ = "movies"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(16), unique=True, index=True)  # qidiruv kodi, masalan "1001"

    title: Mapped[str] = mapped_column(String(256), index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)

    poster_file_id: Mapped[str | None] = mapped_column(String(256), nullable=True)

    genre_id: Mapped[int | None] = mapped_column(ForeignKey("genres.id"), nullable=True)
    genre: Mapped["Genre | None"] = relationship(back_populates="movies")

    is_vip_only: Mapped[bool] = mapped_column(Boolean, default=False)
    views_count: Mapped[int] = mapped_column(Integer, default=0)

    is_published: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    episodes: Mapped[list["Episode"]] = relationship(
        back_populates="movie", cascade="all, delete-orphan", order_by="Episode.part_number"
    )
    favorited_by: Mapped[list["Favorite"]] = relationship(back_populates="movie", cascade="all, delete-orphan")
    watched_later_by: Mapped[list["WatchLater"]] = relationship(back_populates="movie", cascade="all, delete-orphan")
    comments: Mapped[list["Comment"]] = relationship(back_populates="movie", cascade="all, delete-orphan")


# ---------------------------------------------------------------------------
# Qism (Episode) — har bir kino faylining o'zi
# ---------------------------------------------------------------------------
class Episode(Base):
    __tablename__ = "episodes"
    __table_args__ = (UniqueConstraint("movie_id", "part_number", name="uq_movie_part"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id"))
    movie: Mapped["Movie"] = relationship(back_populates="episodes")

    part_number: Mapped[int] = mapped_column(Integer, default=1)  # 1, 2, 3...
    title: Mapped[str | None] = mapped_column(String(128), nullable=True)  # masalan "1-qism" yoki ixtiyoriy nom
    file_id: Mapped[str] = mapped_column(String(256))  # Telegram video file_id
    duration_sec: Mapped[int | None] = mapped_column(Integer, nullable=True)

    added_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# Sevimlilar
# ---------------------------------------------------------------------------
class Favorite(Base):
    __tablename__ = "favorites"
    __table_args__ = (UniqueConstraint("user_id", "movie_id", name="uq_user_movie_fav"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id"))
    added_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="favorites")
    movie: Mapped["Movie"] = relationship(back_populates="favorited_by")


# ---------------------------------------------------------------------------
# Keyinroq ko'rish (Watch Later)
# ---------------------------------------------------------------------------
class WatchLater(Base):
    __tablename__ = "watch_later"
    __table_args__ = (UniqueConstraint("user_id", "movie_id", name="uq_user_movie_watchlater"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id"))
    added_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="watch_later")
    movie: Mapped["Movie"] = relationship(back_populates="watched_later_by")


# ---------------------------------------------------------------------------
# Ko'rish tarixi
# ---------------------------------------------------------------------------
class ViewHistory(Base):
    __tablename__ = "view_history"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id"))
    episode_id: Mapped[int | None] = mapped_column(ForeignKey("episodes.id"), nullable=True)
    viewed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="history")


# ---------------------------------------------------------------------------
# Buyurtmalar (foydalanuvchilar so'ragan, hali botda yo'q kinolar)
# ---------------------------------------------------------------------------
class MovieRequest(Base):
    __tablename__ = "movie_requests"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    text: Mapped[str] = mapped_column(String(512))  # foydalanuvchi yozgan kino nomi/so'rovi
    status: Mapped[str] = mapped_column(String(16), default="new")  # new / done / rejected
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# Izohlar (har bir kino ostidagi foydalanuvchi izohlari)
# ---------------------------------------------------------------------------
class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    text: Mapped[str] = mapped_column(String(1024))
    is_hidden: Mapped[bool] = mapped_column(Boolean, default=False)  # admin moderatsiyasi uchun
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    movie: Mapped["Movie"] = relationship(back_populates="comments")
    user: Mapped["User"] = relationship(back_populates="comments")


# ---------------------------------------------------------------------------
# Xabar shablonlari (broadcast uchun tayyor matnlar)
# ---------------------------------------------------------------------------
class MessageTemplate(Base):
    __tablename__ = "message_templates"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128))  # shablon nomi (admin uchun)
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# Rejalashtirilgan xabarlar (kelajakda yuboriladigan broadcastlar)
# ---------------------------------------------------------------------------
class ScheduledBroadcast(Base):
    __tablename__ = "scheduled_broadcasts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    text: Mapped[str] = mapped_column(Text)
    send_at: Mapped[datetime] = mapped_column(DateTime)
    is_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# Shikoyatlar (texnik muammo yoki kontent haqida foydalanuvchi xabarlari)
# ---------------------------------------------------------------------------
class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    movie_id: Mapped[int | None] = mapped_column(ForeignKey("movies.id"), nullable=True)
    text: Mapped[str] = mapped_column(String(1024))
    status: Mapped[str] = mapped_column(String(16), default="new")  # new / resolved
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# Bot sozlamalari (key-value, Welcome Media/Matn, Texnik uzilish va h.k.)
# ---------------------------------------------------------------------------
class BotSetting(Base):
    __tablename__ = "bot_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str | None] = mapped_column(Text, nullable=True)
