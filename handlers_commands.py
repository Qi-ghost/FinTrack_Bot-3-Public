from datetime import date

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

import config
import keyboards as kb
import sheets
from states import EditFSM

router = Router()


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "👋 Привет! Я <b>FinTrack</b> — бот для учёта личных и рабочих финансов.\n\n"
        "Просто отправь сумму числом (например <code>250</code>), и я предложу, куда её записать.\n\n"
        "<b>Команды:</b>\n"
        "/today — сводка за сегодня\n"
        "/month ММ.ГГГГ — сводка за месяц (без аргумента — текущий)\n"
        "/debts — текущие долги поставщикам и клиентам\n"
        "/undo — удалить последнюю запись\n"
        "/edit — изменить последнюю запись"
    )


@router.message(Command("today"))
async def cmd_today(message: Message, state: FSMContext):
    await state.clear()
    today_str = date.today().strftime(config.DATE_FORMAT)
    try:
        family, work_in, work_out = sheets.get_today_summary(today_str)
    except Exception as e:
        await message.answer(f"⚠️ Не удалось получить данные из таблицы: {e}")
        return

    await message.answer(
        f"📅 <b>Сегодня ({today_str})</b>\n\n"
        f"👨‍👩‍👧‍👦 Семья (расходы): {family:g}\n"
        f"💼 Работа — приход: {work_in:g}\n"
        f"💼 Работа — расход: {work_out:g}\n"
        f"💼 Работа — итого: {work_in - work_out:g}"
    )


@router.message(Command("month"))
async def cmd_month(message: Message, state: FSMContext):
    await state.clear()
    parts = message.text.split(maxsplit=1)
    month_str = parts[1].strip() if len(parts) > 1 else date.today().strftime("%m.%Y")

    try:
        family, work_in, work_out, balance = sheets.get_month_summary(month_str)
    except Exception as e:
        await message.answer(f"⚠️ Не удалось получить данные из таблицы: {e}")
        return

    await message.answer(
        f"📊 <b>Сводка за {month_str}</b>\n\n"
        f"👨‍👩‍👧‍👦 Расходы Семья: {family:g}\n"
        f"💼 Приходы Работа: {work_in:g}\n"
        f"💼 Расходы Работа: {work_out:g}\n"
        f"⚖️ Баланс: {balance:g}"
    )


@router.message(Command("debts"))
async def cmd_debts(message: Message, state: FSMContext):
    await state.clear()
    try:
        suppliers, clients = sheets.get_all_debts()
    except Exception as e:
        await message.answer(f"⚠️ Не удалось получить данные из таблицы: {e}")
        return

    lines = ["📦 <b>Долги поставщикам:</b>"]
    active_suppliers = {n: d for n, d in suppliers.items() if abs(d) > 0.001}
    if active_suppliers:
        lines += [f"  • {name}: {debt:g}" for name, debt in active_suppliers.items()]
    else:
        lines.append("  нет долгов")

    lines.append("")
    lines.append("🧾 <b>Долги клиентов:</b>")
    active_clients = {n: d for n, d in clients.items() if abs(d) > 0.001}
    if active_clients:
        lines += [f"  • {name}: {debt:g}" for name, debt in active_clients.items()]
    else:
        lines.append("  нет долгов")

    await message.answer("\n".join(lines))


@router.message(Command("undo"))
async def cmd_undo(message: Message, state: FSMContext):
    await state.clear()
    try:
        ok, text = sheets.undo_last_entry(message.from_user.id)
    except Exception as e:
        await message.answer(f"⚠️ Ошибка: {e}")
        return
    await message.answer(text)


@router.message(Command("edit"))
async def cmd_edit(message: Message, state: FSMContext):
    await state.clear()
    action = sheets.get_last_action(message.from_user.id)
    if not action:
        await message.answer("Нет записи для редактирования.")
        return
    await state.set_state(EditFSM.choosing_field)
    await message.answer("Что изменить в последней записи?", reply_markup=kb.edit_field_kb())


@router.callback_query(EditFSM.choosing_field, F.data.startswith("editfield:"))
async def edit_choose_field(call: CallbackQuery, state: FSMContext):
    field = call.data.split(":", 1)[1]
    await state.update_data(field=field)

    action = sheets.get_last_action(call.from_user.id)
    if not action:
        await state.clear()
        await call.message.edit_text("Нет записи для редактирования.")
        await call.answer()
        return

    kind = action["kind"]
    await state.set_state(EditFSM.entering_new_value)

    if field == "category" and kind in ("supplier", "client"):
        is_supplier = kind == "supplier"
        options = [
            (config.SUPPLIER_TYPE_IN if is_supplier else config.CLIENT_TYPE_IN, "in"),
            (config.SUPPLIER_TYPE_OUT if is_supplier else config.CLIENT_TYPE_OUT, "out"),
        ]
        await call.message.edit_text("Выберите новый тип операции:", reply_markup=kb.edit_value_options_kb(options))
    elif field == "category" and kind == "family":
        await call.message.edit_text("Выберите новую категорию:", reply_markup=kb.category_kb(config.FAMILY_CATEGORIES))
    elif field == "category" and kind == "work_expense":
        await call.message.edit_text(
            "Выберите новую категорию:", reply_markup=kb.category_kb(config.WORK_EXPENSE_CATEGORIES)
        )
    else:
        prompt = {"amount": "Введите новую сумму:", "description": "Введите новое описание:"}.get(
            field, "Введите новое значение:"
        )
        await call.message.edit_text(prompt)
    await call.answer()


async def apply_edit(target_message: Message, user_id: int, field: str, value):
    try:
        ok, text = sheets.edit_last_field(user_id, field, value)
    except Exception as e:
        await target_message.answer(f"⚠️ Ошибка редактирования: {e}")
        return
    await target_message.answer(text)


@router.callback_query(EditFSM.entering_new_value, F.data.startswith("cat:"))
async def edit_apply_category_button(call: CallbackQuery, state: FSMContext):
    value = call.data.split(":", 1)[1]
    if value == "__custom__":
        await call.message.edit_text("Введите название категории:")
        await call.answer()
        return
    await apply_edit(call.message, call.from_user.id, "category", value)
    await state.clear()
    await call.answer()


@router.callback_query(EditFSM.entering_new_value, F.data.startswith("editval:"))
async def edit_apply_debt_type(call: CallbackQuery, state: FSMContext):
    which = call.data.split(":", 1)[1]  # "in" / "out"
    action = sheets.get_last_action(call.from_user.id)
    if not action:
        await state.clear()
        await call.message.edit_text("Нет записи для редактирования.")
        await call.answer()
        return

    is_supplier = action["kind"] == "supplier"
    if which == "in":
        value = config.SUPPLIER_TYPE_IN if is_supplier else config.CLIENT_TYPE_IN
    else:
        value = config.SUPPLIER_TYPE_OUT if is_supplier else config.CLIENT_TYPE_OUT

    await apply_edit(call.message, call.from_user.id, "category", value)
    await state.clear()
    await call.answer()


@router.message(EditFSM.entering_new_value, F.text)
async def edit_apply_text(message: Message, state: FSMContext):
    data = await state.get_data()
    field = data["field"]
    value = message.text.strip()

    if field == "amount":
        try:
            value = float(value.replace(",", "."))
        except ValueError:
            await message.answer("Нужно ввести число. Попробуйте ещё раз:")
            return

    await apply_edit(message, message.from_user.id, field, value)
    await state.clear()
