from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton


def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Добавить слово"),    KeyboardButton(text="📝 Добавить несколько")],
            [KeyboardButton(text="🔍 Найти слово"),       KeyboardButton(text="📖 Все слова")],
            [KeyboardButton(text="🗑 Удалить слово"),     KeyboardButton(text="📊 Статистика")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите действие..."
    )


def cancel_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Отмена")]],
        resize_keyboard=True
    )


def paginator_kb(offset: int, total: int, limit: int = 10) -> InlineKeyboardMarkup:
    row = []
    if offset > 0:
        row.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"page:{offset - limit}"))
    if offset + limit < total:
        row.append(InlineKeyboardButton(text="Вперёд ▶️", callback_data=f"page:{offset + limit}"))
    return InlineKeyboardMarkup(inline_keyboard=[row]) if row else InlineKeyboardMarkup(inline_keyboard=[])
