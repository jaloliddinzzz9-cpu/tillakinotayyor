"""
ProKinoBot — konfiguratsiya fayli
Barcha sozlamalar va maxfiy ma'lumotlar shu yerda saqlanadi (.env orqali).
"""
import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    # --- Bot sozlamalari ---
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")

    # --- Admin va majburiy obuna ---
    ADMIN_IDS: list[int] = field(
        default_factory=lambda: [
            int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()
        ]
    )
    FORCE_SUB_CHANNELS: list[str] = field(
        default_factory=lambda: [
            ch.strip() for ch in os.getenv("FORCE_SUB_CHANNELS", "").split(",") if ch.strip()
        ]
    )

    # --- Ma'lumotlar bazasi ---
    DB_PATH: str = os.getenv("DB_PATH", "prokinobot.db")

    # --- Kino e'lon kanali (yangi kino/qism qo'shilganda avtomatik post yuboriladi) ---
    POST_CHANNEL: str = os.getenv("POST_CHANNEL", "")  # masalan: @DarkMorabot yoki -1001234567890
    BOT_USERNAME: str = os.getenv("BOT_USERNAME", "")  # deep link uchun, masalan: ProKinoBot (@ siz)

    # --- Sahifalash (pagination) ---
    PAGE_SIZE: int = 8  # katalogda bir sahifada nechta kino chiqishi

    # --- Kino kodi sozlamalari ---
    CODE_MIN_DIGITS: int = 4  # kino kodi necha xonali bo'lishi (masalan 1001)


config = Config()
