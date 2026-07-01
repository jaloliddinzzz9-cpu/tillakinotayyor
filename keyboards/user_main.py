"""
ProKinoBot — Foydalanuvchi uchun asosiy menyu klaviaturasi.
Skrinshotdagi tugmalar tartibida (rasmga muvofiq).
"""
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎬 Katalog"), KeyboardButton(text="🔍 Qidiruv")],
            [KeyboardButton(text="🆕 Yangi kinolar"), KeyboardButton(text="🎲 Tasodifiy")],
            [KeyboardButton(text="❤️ Saqlangan"), KeyboardButton(text="🕘 Keyinroq ko'rish")],
            [KeyboardButton(text="🎭 Janr bo'yicha"), KeyboardButton(text="📅 Yil bo'yicha")],
            [KeyboardButton(text="🏆 TOP kinolar"), KeyboardButton(text="🔥 Trending")],
            [KeyboardButton(text="👤 Profil")],
        ],
        resize_keyboard=True,
    )
