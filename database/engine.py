"""
ProKinoBot — DB ulanish va session boshqaruvi (async SQLAlchemy + aiosqlite).
"""
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from config import config
from database.models import Base

engine = create_async_engine(f"sqlite+aiosqlite:///{config.DB_PATH}", echo=False)
async_session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def init_db() -> None:
    """Bot birinchi marta ishga tushganda jadvallarni yaratadi."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@asynccontextmanager
async def get_session():
    """Handlerlarda `async with get_session() as session:` ko'rinishida ishlatiladi."""
    async with async_session() as session:
        yield session
