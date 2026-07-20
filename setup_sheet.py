"""
Разовый скрипт настройки Google Таблицы под FinTrack.
Запустите один раз: python setup_sheet.py
Создаёт все нужные листы с заголовками и формулами (если их ещё нет).
Существующие данные не удаляются и не перезаписываются.
"""
import gspread
from google.oauth2.service_account import Credentials

import config

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def get_or_create_ws(sh, title, rows=1000, cols=10):
    try:
        return sh.worksheet(title), False
    except gspread.WorksheetNotFound:
        return sh.add_worksheet(title=title, rows=rows, cols=cols), True


def main():
    creds = Credentials.from_service_account_file(config.GOOGLE_CREDENTIALS_FILE, scopes=SCOPES)
    client = gspread.authorize(creds)
    sh = client.open_by_key(config.GOOGLE_SHEET_ID)

    # --- Семья ---
    ws, created = get_or_create_ws(sh, config.SHEET_FAMILY)
    if created or not ws.get_all_values():
        ws.update("A1:E1", [["Дата", "Сумма", "Тип", "Категория", "Описание"]])
        print(f"✔ Лист «{config.SHEET_FAMILY}» готов")

    # --- Работа (два блока: A-D приходы, F-I расходы) ---
    ws, created = get_or_create_ws(sh, config.SHEET_WORK)
    if created or not ws.get_all_values():
        ws.update("A1:D1", [["ПРИХОДЫ", "", "", ""]])
        ws.update("F1:I1", [["РАСХОДЫ", "", "", ""]])
        ws.update("A2:D2", [["Дата", "Сумма", "Категория", "Описание"]])
        ws.update("F2:I2", [["Дата", "Сумма", "Категория", "Описание"]])
        print(f"✔ Лист «{config.SHEET_WORK}» готов")

    # --- Поставщики ---
    ws, created = get_or_create_ws(sh, config.SHEET_SUPPLIERS)
    if created or not ws.get_all_values():
        ws.update("A1:F1", [["Дата", "Поставщик", "Сумма операции", "Тип", "Описание", "Текущий долг"]])
        print(f"✔ Лист «{config.SHEET_SUPPLIERS}» готов")

    # --- Клиенты ---
    ws, created = get_or_create_ws(sh, config.SHEET_CLIENTS)
    if created or not ws.get_all_values():
        ws.update("A1:F1", [["Дата", "Клиент", "Сумма операции", "Тип", "Описание", "Текущий долг"]])
        print(f"✔ Лист «{config.SHEET_CLIENTS}» готов")

    # --- Долги поставщикам (авто-сводка формулами) ---
    ws, created = get_or_create_ws(sh, config.SHEET_SUPPLIER_DEBTS)
    if created or not ws.get_all_values():
        ws.update("A1:B1", [["Поставщик", "Текущий долг"]])
        ws.update("A2", [["=UNIQUE(FILTER(Поставщики!B2:B, Поставщики!B2:B<>\"\"))"]],
                  value_input_option="USER_ENTERED")
        ws.update("B2", [[
            "=ARRAYFORMULA(IF(A2:A=\"\",\"\","
            "SUMIFS(Поставщики!C:C,Поставщики!B:B,A2:A,Поставщики!D:D,\"📥 Приход (долг)\")"
            "-SUMIFS(Поставщики!C:C,Поставщики!B:B,A2:A,Поставщики!D:D,\"📤 Расход (оплата)\")))"
        ]], value_input_option="USER_ENTERED")
        print(f"✔ Лист «{config.SHEET_SUPPLIER_DEBTS}» готов (формулы UNIQUE/SUMIFS)")

    # --- Итоги (по текущему месяцу, формулами) ---
    ws, created = get_or_create_ws(sh, config.SHEET_SUMMARY)
    if created or not ws.get_all_values():
        ws.update("A1:E1", [["Месяц", "Расходы Семья", "Приходы Работа", "Расходы Работа", "Баланс"]])
        ws.update("A2", [["=TEXT(TODAY(),\"MM.YYYY\")"]], value_input_option="USER_ENTERED")
        ws.update("B2", [["=SUMPRODUCT((RIGHT(Семья!A2:A,7)=A2)*(Семья!B2:B))"]], value_input_option="USER_ENTERED")
        ws.update("C2", [["=SUMPRODUCT((RIGHT(Работа!A2:A,7)=A2)*(Работа!B2:B))"]], value_input_option="USER_ENTERED")
        ws.update("D2", [["=SUMPRODUCT((RIGHT(Работа!F2:F,7)=A2)*(Работа!G2:G))"]], value_input_option="USER_ENTERED")
        ws.update("E2", [["=C2-D2-B2"]], value_input_option="USER_ENTERED")
        print(f"✔ Лист «{config.SHEET_SUMMARY}» готов (формулы за текущий месяц)")

    print("\nГотово! Таблица настроена. Можно запускать бота: python main.py")


if __name__ == "__main__":
    main()
