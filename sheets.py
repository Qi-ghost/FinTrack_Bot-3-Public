import json
import os

import gspread
from google.oauth2.service_account import Credentials

import config

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

LAST_ACTIONS_FILE = os.path.join(os.path.dirname(__file__), "last_actions.json")

_client = None
_spreadsheet = None

# ---------------------------------------------------------------------------
# Подключение к Google
# ---------------------------------------------------------------------------

def get_client():
    global _client
    if _client is None:
        creds = Credentials.from_service_account_file(
            config.GOOGLE_CREDENTIALS_FILE, scopes=SCOPES
        )
        _client = gspread.authorize(creds)
    return _client


def get_spreadsheet():
    global _spreadsheet
    if _spreadsheet is None:
        _spreadsheet = get_client().open_by_key(config.GOOGLE_SHEET_ID)
    return _spreadsheet


def get_ws(sheet_name: str):
    return get_spreadsheet().worksheet(sheet_name)


def _next_row_index(ws, col: int = 1) -> int:
    return len(ws.col_values(col)) + 1


def _to_float(value) -> float:
    if value in (None, ""):
        return 0.0
    return float(str(value).replace(",", "."))


# ---------------------------------------------------------------------------
# Столбцы для каждого "вида" записи (используется для undo/edit)
# ---------------------------------------------------------------------------

_FIELD_COLUMNS = {
    "family":       {"amount": 2, "category": 4, "description": 5},
    "work_income":  {"amount": 2, "category": 3, "description": 4},
    "work_expense": {"amount": 7, "category": 8, "description": 9},
    "supplier":     {"amount": 3, "category": 4, "description": 5},
    "client":       {"amount": 3, "category": 4, "description": 5},
}


def get_col(kind: str, field: str) -> int:
    return _FIELD_COLUMNS[kind][field]


# ---------------------------------------------------------------------------
# Добавление записей
# ---------------------------------------------------------------------------

def append_family(date_str: str, amount: float, category: str, description: str) -> dict:
    ws = get_ws(config.SHEET_FAMILY)
    row_idx = _next_row_index(ws, col=1)
    ws.append_row(
        [date_str, amount, "💸 Расход", category, description],
        value_input_option="USER_ENTERED",
    )
    return {"sheet": config.SHEET_FAMILY, "row": row_idx, "block": None, "kind": "family"}


def append_work(date_str: str, amount: float, category: str, description: str, is_income: bool) -> dict:
    ws = get_ws(config.SHEET_WORK)
    if is_income:
        row_idx = _next_row_index(ws, col=1)
        ws.update(f"A{row_idx}:D{row_idx}", [[date_str, amount, category, description]],
                  value_input_option="USER_ENTERED")
        return {"sheet": config.SHEET_WORK, "row": row_idx, "block": "left", "kind": "work_income"}
    else:
        row_idx = _next_row_index(ws, col=6)
        ws.update(f"F{row_idx}:I{row_idx}", [[date_str, amount, category, description]],
                  value_input_option="USER_ENTERED")
        return {"sheet": config.SHEET_WORK, "row": row_idx, "block": "right", "kind": "work_expense"}


def _compute_debt(ws, name: str, type_in_label: str, exclude_row: int | None = None) -> float:
    values = ws.get_all_values()
    total = 0.0
    for i, row in enumerate(values[1:], start=2):
        if exclude_row and i == exclude_row:
            continue
        if len(row) < 4:
            continue
        if row[1].strip() == name:
            try:
                amt = _to_float(row[2])
            except ValueError:
                continue
            if row[3] == type_in_label:
                total += amt
            else:
                total -= amt
    return total


def append_debt_entry(sheet_name: str, name: str, amount: float, type_label: str,
                       description: str, date_str: str, type_in_label: str) -> dict:
    ws = get_ws(sheet_name)
    row_idx = _next_row_index(ws, col=1)
    total = _compute_debt(ws, name, type_in_label)
    total += amount if type_label == type_in_label else -amount
    ws.append_row(
        [date_str, name, amount, type_label, description, total],
        value_input_option="USER_ENTERED",
    )
    kind = "supplier" if sheet_name == config.SHEET_SUPPLIERS else "client"
    return {
        "sheet": sheet_name, "row": row_idx, "block": None, "kind": kind,
        "name": name, "type_label": type_label, "type_in_label": type_in_label,
    }


def get_recent_names(sheet_name: str, limit: int = 8) -> list[str]:
    ws = get_ws(sheet_name)
    values = ws.col_values(2)[1:]
    names = []
    for n in reversed(values):
        if n and n not in names:
            names.append(n)
        if len(names) >= limit:
            break
    return names


# ---------------------------------------------------------------------------
# Сводки /today и /month
# ---------------------------------------------------------------------------

def get_today_summary(today_str: str):
    ws = get_ws(config.SHEET_FAMILY)
    rows = ws.get_all_values()[1:]
    family_total = sum(
        _to_float(r[1]) for r in rows if len(r) > 1 and r[0] == today_str and r[1]
    )

    ws2 = get_ws(config.SHEET_WORK)
    rows2 = ws2.get_all_values()[1:]
    work_income = sum(
        _to_float(r[1]) for r in rows2 if len(r) > 1 and r[0] == today_str and r[1]
    )
    work_expense = sum(
        _to_float(r[6]) for r in rows2 if len(r) > 6 and r[5] == today_str and r[6]
    )
    return family_total, work_income, work_expense


def get_month_summary(month_str: str):
    """month_str в формате ММ.ГГГГ, сравнивается с окончанием даты ДД.ММ.ГГГГ."""
    def in_month(d: str) -> bool:
        return d.endswith(month_str)

    ws = get_ws(config.SHEET_FAMILY)
    rows = ws.get_all_values()[1:]
    family_total = sum(
        _to_float(r[1]) for r in rows if len(r) > 1 and r[1] and in_month(r[0])
    )

    ws2 = get_ws(config.SHEET_WORK)
    rows2 = ws2.get_all_values()[1:]
    work_income = sum(
        _to_float(r[1]) for r in rows2 if len(r) > 1 and r[1] and in_month(r[0])
    )
    work_expense = sum(
        _to_float(r[6]) for r in rows2 if len(r) > 6 and r[6] and in_month(r[5])
    )
    balance = work_income - work_expense - family_total
    return family_total, work_income, work_expense, balance


def _last_debt_per_name(sheet_name: str) -> dict:
    ws = get_ws(sheet_name)
    rows = ws.get_all_values()[1:]
    last_debt = {}
    for r in rows:
        if len(r) < 6 or not r[1]:
            continue
        try:
            debt = _to_float(r[5])
        except ValueError:
            continue
        last_debt[r[1]] = debt
    return last_debt


def get_all_debts():
    return _last_debt_per_name(config.SHEET_SUPPLIERS), _last_debt_per_name(config.SHEET_CLIENTS)


# ---------------------------------------------------------------------------
# Хранение "последнего действия" пользователя (для /undo и /edit)
# ---------------------------------------------------------------------------

def _load_last_actions() -> dict:
    if os.path.exists(LAST_ACTIONS_FILE):
        with open(LAST_ACTIONS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def _save_last_actions(data: dict) -> None:
    with open(LAST_ACTIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def save_last_action(user_id: int, action: dict) -> None:
    data = _load_last_actions()
    data[str(user_id)] = action
    _save_last_actions(data)


def get_last_action(user_id: int):
    return _load_last_actions().get(str(user_id))


def clear_last_action(user_id: int) -> None:
    data = _load_last_actions()
    data.pop(str(user_id), None)
    _save_last_actions(data)


# ---------------------------------------------------------------------------
# /undo и /edit
# ---------------------------------------------------------------------------

def undo_last_entry(user_id: int):
    action = get_last_action(user_id)
    if not action:
        return False, "Нет записей для отмены."

    ws = get_ws(action["sheet"])
    row = action["row"]
    block = action.get("block")

    if action["sheet"] == config.SHEET_WORK:
        rng = f"A{row}:D{row}" if block == "left" else f"F{row}:I{row}"
        ws.update(rng, [["", "", "", ""]])
    elif action["sheet"] == config.SHEET_FAMILY:
        ws.update(f"A{row}:E{row}", [["", "", "", "", ""]])
    else:  # Поставщики / Клиенты
        ws.update(f"A{row}:F{row}", [["", "", "", "", "", ""]])

    clear_last_action(user_id)
    return True, "✅ Последняя запись удалена (строка очищена)."


def edit_last_field(user_id: int, field: str, new_value):
    action = get_last_action(user_id)
    if not action:
        return False, "Нет записи для редактирования."

    ws = get_ws(action["sheet"])
    row = action["row"]
    kind = action["kind"]
    col = get_col(kind, field)

    ws.update_cell(row, col, new_value)

    if kind in ("supplier", "client"):
        name = action["name"]
        type_in_label = action["type_in_label"]
        current_type = new_value if field == "category" else action["type_label"]

        amount_col = get_col(kind, "amount")
        amount = _to_float(ws.cell(row, amount_col).value)

        total = _compute_debt(ws, name, type_in_label, exclude_row=row)
        total += amount if current_type == type_in_label else -amount
        ws.update_cell(row, 6, total)

        if field == "category":
            action["type_label"] = new_value
            save_last_action(user_id, action)

    return True, "✅ Запись обновлена."
