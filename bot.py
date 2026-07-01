"""
ProKinoBot — Botni ishga tushiruvchi asosiy fayl.

Ishga tushirish:
    python bot.py
"""
import asyncio
import logging
from datetime import datetime

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import config
from database.crud import get_due_broadcasts, get_all_user_telegram_ids, mark_broadcast_sent
from database.engine import init_db, get_session
from handlers.admin import broadcast as admin_broadcast
from handlers.admin import content as admin_content
from handlers.admin import edit as admin_edit
from handlers.admin import moderation as admin_moderation
from handlers.admin import panel as admin_panel
from handlers.admin import settings_ext as admin_settings_ext
from handlers.admin import users as admin_users
from handlers.user import catalog, filters, lists, requests as user_requests, search, start
from middlewares.force_sub import ForceSubMiddleware
from middlewares.maintenance import MaintenanceMiddleware

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


async def scheduled_broadcast_worker(bot: Bot) -> None:
    """Har daqiqada rejalashtirilgan xabarlar vaqti kelganini tekshiradi va yuboradi."""
    while True:
        try:
            async with get_session() as session:
                due = await get_due_broadcasts(session, datetime.utcnow())

            for item in due:
                async with get_session() as session:
                    user_ids = await get_all_user_telegram_ids(session)

                sent = 0
                for uid in user_ids:
                    try:
                        await bot.send_message(chat_id=uid, text=item.text)
                        sent += 1
                    except Exception:
                        pass
                    await asyncio.sleep(0.05)

                async with get_session() as session:
                    await mark_broadcast_sent(session, item.id)

                logger.info(f"Rejalashtirilgan xabar yuborildi (ID: {item.id}), {sent} ta foydalanuvchiga.")
        except Exception as e:
            logger.error(f"Rejalashtirilgan xabar workerida xatolik: {e}")

        await asyncio.sleep(60)


async def main() -> None:
    if not config.BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN topilmadi! .env faylida BOT_TOKEN ni belgilang.")

    bot = Bot(token=config.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())

    # Texnik uzilish middleware'i — birinchi ishlashi kerak (adminlar bundan ham ozod)
    dp.message.middleware(MaintenanceMiddleware())
    dp.callback_query.middleware(MaintenanceMiddleware())

    # Majburiy obuna middleware'i — har bir xabar/tugma uchun ishlaydi (adminlardan tashqari)
    dp.message.middleware(ForceSubMiddleware())
    dp.callback_query.middleware(ForceSubMiddleware())

    # Admin handlerlar birinchi ro'yxatdan o'tishi kerak (FSM va komandalar uchun)
    dp.include_router(admin_panel.router)
    dp.include_router(admin_content.router)
    dp.include_router(admin_edit.router)
    dp.include_router(admin_users.router)
    dp.include_router(admin_moderation.router)
    dp.include_router(admin_broadcast.router)
    dp.include_router(admin_settings_ext.router)
    dp.include_router(start.router)
    dp.include_router(search.router)
    dp.include_router(filters.router)
    dp.include_router(lists.router)
    dp.include_router(user_requests.router)
    dp.include_router(catalog.router)

    await init_db()
    logger.info("Ma'lumotlar bazasi tayyor.")

    asyncio.create_task(scheduled_broadcast_worker(bot))
    logger.info("Rejalashtirilgan xabarlar worker'i ishga tushdi.")

    logger.info("ProKinoBot ishga tushdi...")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot to'xtatildi.")
