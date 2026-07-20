from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

import config


def destination_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="👨‍👩‍👧‍👦 Семья", callback_data="dest:family")
    b.button(text="💼 Работа", callback_data="dest:work")
    b.button(text="📦 Поставщики", callback_data="dest:suppliers")
    b.button(text="🧾 Клиенты", callback_data="dest:clients")
    b.adjust(2, 2)
    return b.as_markup()


def work_type_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="💰 Приход", callback_data="worktype:income")
    b.button(text="💸 Расход", callback_data="worktype:expense")
    b.adjust(2)
    return b.as_markup()


def debt_type_kb(is_supplier: bool) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    if is_supplier:
        b.button(text=config.SUPPLIER_TYPE_IN, callback_data="debttype:in")
        b.button(text=config.SUPPLIER_TYPE_OUT, callback_data="debttype:out")
    else:
        b.button(text=config.CLIENT_TYPE_IN, callback_data="debttype:in")
        b.button(text=config.CLIENT_TYPE_OUT, callback_data="debttype:out")
    b.adjust(1)
    return b.as_markup()


def category_kb(categories: list[str]) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for cat in categories:
        b.button(text=cat, callback_data=f"cat:{cat}")
    b.button(text="➕ Другая", callback_data="cat:__custom__")
    b.adjust(2)
    return b.as_markup()


def recent_names_kb(names: list[str]) -> InlineKeyboardMarkup:
    """Кнопки быстрого выбора из недавно использованных поставщиков/клиентов."""
    b = InlineKeyboardBuilder()
    for name in names[:8]:
        b.button(text=name, callback_data=f"name:{name}")
    b.button(text="✏️ Ввести новое имя", callback_data="name:__custom__")
    b.adjust(2)
    return b.as_markup()


def skip_description_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="⏭ Пропустить", callback_data="desc:skip")
    return b.as_markup()


def date_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="📅 Сегодня", callback_data="date:today")
    b.button(text="🗓 Другая дата", callback_data="date:custom")
    b.adjust(2)
    return b.as_markup()


def edit_field_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="Сумма", callback_data="editfield:amount")
    b.button(text="Категория", callback_data="editfield:category")
    b.button(text="Описание", callback_data="editfield:description")
    b.adjust(1)
    return b.as_markup()


def edit_value_options_kb(options: list[tuple[str, str]]) -> InlineKeyboardMarkup:
    """options: список пар (отображаемый текст, короткое значение для callback_data)."""
    b = InlineKeyboardBuilder()
    for text, value in options:
        b.button(text=text, callback_data=f"editval:{value}")
    b.adjust(1)
    return b.as_markup()


def cancel_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="❌ Отмена", callback_data="cancel")
    return b.as_markup()
