import re
from datetime import date, datetime

from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

import config
import keyboards as kb
import sheets
from states import EntryFSM

router = Router()

AMOUNT_RE = re.compile(r"^\d+([.,]\d{1,2})?$")


def fmt(amount: float) -> str:
    return f"{amount:g}"


@router.message(StateFilter(None), F.text.regexp(AMOUNT_RE.pattern))
async def start_entry(message: Message, state: FSMContext):
    amount = float(message.text.replace(",", "."))
    await state.update_data(amount=amount)
    await state.set_state(EntryFSM.choosing_destination)
    await message.answer(
        f"Сумма: <b>{fmt(amount)}</b>\nКуда записать?",
        reply_markup=kb.destination_kb(),
    )


@router.callback_query(EntryFSM.choosing_destination, F.data.startswith("dest:"))
async def choose_destination(call: CallbackQuery, state: FSMContext):
    dest = call.data.split(":", 1)[1]
    await state.update_data(destination=dest)

    if dest == "family":
        await state.set_state(EntryFSM.choosing_category)
        await call.message.edit_text("Категория (Семья):", reply_markup=kb.category_kb(config.FAMILY_CATEGORIES))
    elif dest == "work":
        await state.set_state(EntryFSM.choosing_work_type)
        await call.message.edit_text("Работа — приход или расход?", reply_markup=kb.work_type_kb())
    elif dest == "suppliers":
        await state.set_state(EntryFSM.choosing_debt_type)
        await call.message.edit_text("Тип операции (Поставщики):", reply_markup=kb.debt_type_kb(is_supplier=True))
    elif dest == "clients":
        await state.set_state(EntryFSM.choosing_debt_type)
        await call.message.edit_text("Тип операции (Клиенты):", reply_markup=kb.debt_type_kb(is_supplier=False))
    await call.answer()


@router.callback_query(EntryFSM.choosing_work_type, F.data.startswith("worktype:"))
async def choose_work_type(call: CallbackQuery, state: FSMContext):
    wtype = call.data.split(":", 1)[1]
    await state.update_data(work_type=wtype)

    if wtype == "income":
        await state.update_data(category=config.WORK_INCOME_LABEL)
        await state.set_state(EntryFSM.entering_description)
        await call.message.edit_text(
            "Описание (необязательно) — напишите текст или нажмите «Пропустить»:",
            reply_markup=kb.skip_description_kb(),
        )
    else:
        await state.set_state(EntryFSM.choosing_category)
        await call.message.edit_text(
            "Категория (Работа — расход):", reply_markup=kb.category_kb(config.WORK_EXPENSE_CATEGORIES)
        )
    await call.answer()


@router.callback_query(EntryFSM.choosing_debt_type, F.data.startswith("debttype:"))
async def choose_debt_type(call: CallbackQuery, state: FSMContext):
    debt_type = call.data.split(":", 1)[1]  # "in" / "out"
    data = await state.get_data()
    is_supplier = data["destination"] == "suppliers"

    if is_supplier:
        type_label = config.SUPPLIER_TYPE_IN if debt_type == "in" else config.SUPPLIER_TYPE_OUT
        type_in_label = config.SUPPLIER_TYPE_IN
        sheet_name = config.SHEET_SUPPLIERS
        label = "поставщика"
    else:
        type_label = config.CLIENT_TYPE_IN if debt_type == "in" else config.CLIENT_TYPE_OUT
        type_in_label = config.CLIENT_TYPE_IN
        sheet_name = config.SHEET_CLIENTS
        label = "клиента"

    await state.update_data(type_label=type_label, type_in_label=type_in_label, sheet_name=sheet_name)
    await state.set_state(EntryFSM.entering_name)

    recent = sheets.get_recent_names(sheet_name)
    if recent:
        await call.message.edit_text(
            f"Выберите {label} из списка или введите новое имя:", reply_markup=kb.recent_names_kb(recent)
        )
    else:
        await call.message.edit_text(f"Введите имя {label}:")
    await call.answer()


@router.callback_query(EntryFSM.entering_name, F.data.startswith("name:"))
async def choose_name_button(call: CallbackQuery, state: FSMContext):
    value = call.data.split(":", 1)[1]
    if value == "__custom__":
        await call.message.edit_text("Введите имя:")
        await call.answer()
        return
    await state.update_data(name=value)
    await state.set_state(EntryFSM.entering_description)
    await call.message.edit_text(
        "Описание (необязательно) — напишите текст или нажмите «Пропустить»:",
        reply_markup=kb.skip_description_kb(),
    )
    await call.answer()


@router.message(EntryFSM.entering_name, F.text)
async def choose_name_text(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await state.set_state(EntryFSM.entering_description)
    await message.answer(
        "Описание (необязательно) — напишите текст или нажмите «Пропустить»:",
        reply_markup=kb.skip_description_kb(),
    )


@router.callback_query(EntryFSM.choosing_category, F.data.startswith("cat:"))
async def choose_category(call: CallbackQuery, state: FSMContext):
    value = call.data.split(":", 1)[1]
    if value == "__custom__":
        await state.set_state(EntryFSM.entering_custom_category)
        await call.message.edit_text("Введите название категории:")
        await call.answer()
        return
    await state.update_data(category=value)
    await state.set_state(EntryFSM.entering_description)
    await call.message.edit_text(
        "Описание (необязательно) — напишите текст или нажмите «Пропустить»:",
        reply_markup=kb.skip_description_kb(),
    )
    await call.answer()


@router.message(EntryFSM.entering_custom_category, F.text)
async def custom_category(message: Message, state: FSMContext):
    await state.update_data(category=message.text.strip())
    await state.set_state(EntryFSM.entering_description)
    await message.answer(
        "Описание (необязательно) — напишите текст или нажмите «Пропустить»:",
        reply_markup=kb.skip_description_kb(),
    )


@router.callback_query(EntryFSM.entering_description, F.data == "desc:skip")
async def skip_description(call: CallbackQuery, state: FSMContext):
    await state.update_data(description="")
    await state.set_state(EntryFSM.choosing_date)
    await call.message.edit_text("Дата записи:", reply_markup=kb.date_kb())
    await call.answer()


@router.message(EntryFSM.entering_description, F.text)
async def enter_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text.strip())
    await state.set_state(EntryFSM.choosing_date)
    await message.answer("Дата записи:", reply_markup=kb.date_kb())


async def save_and_reply(target_message: Message, state: FSMContext, user_id: int, date_str: str):
    data = await state.get_data()
    destination = data["destination"]
    description = data.get("description", "")
    amount = data["amount"]

    try:
        if destination == "family":
            action = sheets.append_family(date_str, amount, data["category"], description)
            text = f"✅ Записано в «Семья»: {fmt(amount)} — {data['category']}"
        elif destination == "work":
            is_income = data["work_type"] == "income"
            action = sheets.append_work(date_str, amount, data["category"], description, is_income)
            label = "приход" if is_income else "расход"
            text = f"✅ Записано в «Работа» ({label}): {fmt(amount)} — {data['category']}"
        else:
            sheet_name = data["sheet_name"]
            action = sheets.append_debt_entry(
                sheet_name, data["name"], amount, data["type_label"], description, date_str, data["type_in_label"]
            )
            text = f"✅ Записано в «{sheet_name}»: {data['name']} — {fmt(amount)} ({data['type_label']})"
    except Exception as e:
        await state.clear()
        await target_message.answer(f"⚠️ Ошибка записи в таблицу: {e}")
        return

    sheets.save_last_action(user_id, action)
    await state.clear()
    await target_message.answer(text + "\n\nОтменить — /undo, изменить — /edit")


@router.callback_query(EntryFSM.choosing_date, F.data == "date:today")
async def date_today(call: CallbackQuery, state: FSMContext):
    today_str = date.today().strftime(config.DATE_FORMAT)
    await call.message.edit_text("Сохраняю…")
    await save_and_reply(call.message, state, call.from_user.id, today_str)
    await call.answer()


@router.callback_query(EntryFSM.choosing_date, F.data == "date:custom")
async def date_custom(call: CallbackQuery, state: FSMContext):
    await state.set_state(EntryFSM.entering_custom_date)
    await call.message.edit_text("Введите дату в формате ДД.ММ.ГГГГ:")
    await call.answer()


@router.message(EntryFSM.entering_custom_date, F.text)
async def date_custom_text(message: Message, state: FSMContext):
    text = message.text.strip()
    try:
        datetime.strptime(text, config.DATE_FORMAT)
    except ValueError:
        await message.answer("Неверный формат. Введите дату как ДД.ММ.ГГГГ, например 05.07.2026")
        return
    await message.answer("Сохраняю…")
    await save_and_reply(message, state, message.from_user.id, text)


@router.callback_query(F.data == "cancel")
async def cancel(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("❌ Отменено.")
    await call.answer()
