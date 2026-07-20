import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# --- Основные секреты (берутся из переменных окружения / .env) ---
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")  # ID таблицы из её URL
GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")

# Список Telegram ID, которым разрешено пользоваться ботом.
# Пример в .env: ALLOWED_USERS=123456789,987654321
_allowed_raw = os.getenv("ALLOWED_USERS", "")
ALLOWED_USERS = {int(x.strip()) for x in _allowed_raw.split(",") if x.strip()}

# --- Названия листов в Google Таблице ---
SHEET_FAMILY = "Семья"
SHEET_WORK = "Работа"
SHEET_SUPPLIERS = "Поставщики"
SHEET_CLIENTS = "Клиенты"
SHEET_SUPPLIER_DEBTS = "Долги поставщикам"
SHEET_SUMMARY = "Итоги"

ALL_SHEETS = [
    SHEET_FAMILY,
    SHEET_WORK,
    SHEET_SUPPLIERS,
    SHEET_CLIENTS,
    SHEET_SUPPLIER_DEBTS,
    SHEET_SUMMARY,
]

# --- Категории ---
FAMILY_CATEGORIES = ["Продукты", "Транспорт", "Здоровье", "Одежда", "Развлечения", "Прочее"]
WORK_EXPENSE_CATEGORIES = ["Фура", "Грузчики", "Аренда", "Зарплата", "Товар", "Прочее"]
WORK_INCOME_LABEL = "💰 Приход"

# --- Метки типов операций для Поставщиков / Клиентов ---
# ВАЖНО: эти строки должны точно совпадать с формулами в setup_sheet.py
# (лист "Долги поставщикам" ищет их по точному тексту).
SUPPLIER_TYPE_IN = "📥 Приход (долг)"
SUPPLIER_TYPE_OUT = "📤 Расход (оплата)"
CLIENT_TYPE_IN = "📥 Начислено (долг клиента)"
CLIENT_TYPE_OUT = "📤 Оплачено (приход от клиента)"

DATE_FORMAT = "%d.%m.%Y"
