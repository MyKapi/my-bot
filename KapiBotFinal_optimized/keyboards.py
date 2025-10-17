# keyboards.py
from __future__ import annotations
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from aiogram.types import KeyboardButton
from config import CATEGORIES
from database import fetch_query, fetch_val

def create_categories_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text="Tik-Tok mod (последняя версия)"))
    builder.row(
        KeyboardButton(text="Стрим. Сервисы"),
        KeyboardButton(text="Музыка"),
        KeyboardButton(text="Монтаж")
    )
    builder.row(
        KeyboardButton(text="VPN"),
        KeyboardButton(text="Кастомизация"),
        KeyboardButton(text="Другое")
    )
    builder.row(KeyboardButton(text="О нас"))
    return builder.as_markup(resize_keyboard=True)

async def create_software_keyboard(category: str, page: int = 0):
    PER_PAGE = 6
    offset = page * PER_PAGE

    softwares = await fetch_query(
        "SELECT id, name FROM softwares WHERE category = ? ORDER BY id DESC LIMIT ? OFFSET ?",
        (category, PER_PAGE, offset)
    )

    builder = ReplyKeyboardBuilder()
    for _, name in softwares:
        builder.add(KeyboardButton(text=name))
    builder.adjust(3)

    nav = []
    if page > 0:
        nav.append(KeyboardButton(text="⬅️ Назад"))
    total = await fetch_val("SELECT COUNT(*) FROM softwares WHERE category = ?", (category,)) or 0
    if (page + 1) * PER_PAGE < total:
        nav.append(KeyboardButton(text="Далее ➡️"))
    if nav:
        builder.row(*nav)

    builder.row(KeyboardButton(text="Главная"))
    return builder.as_markup(resize_keyboard=True)
