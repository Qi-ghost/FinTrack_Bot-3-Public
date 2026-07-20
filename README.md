# FinTrack — Telegram-бот учёта финансов

Бот на **aiogram 3** + **gspread**, который пишет расходы/приходы прямо в Google Таблицу:
семья, работа, поставщики (долги), клиенты (долги). Команды `/today`, `/month`, `/debts`,
`/undo`, `/edit`.

## Структура проекта

```
fintrack_bot/
├── main.py                # точка входа, запуск polling
├── config.py              # токены, доступ, категории, названия листов
├── states.py               # состояния FSM (диалоги)
├── keyboards.py            # инлайн-клавиатуры
├── handlers_entry.py        # сценарий: сумма → категория → описание → дата → запись
├── handlers_commands.py     # /start /today /month /debts /undo /edit
├── access.py                # ограничение доступа по Telegram ID
├── sheets.py                 # вся работа с Google Sheets, undo/edit, долги, сводки
├── setup_sheet.py            # разовый скрипт создания листов/заголовков/формул
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## 1. Создание бота в Telegram

1. Откройте [@BotFather](https://t.me/BotFather), отправьте `/newbot`, следуйте инструкциям.
2. Сохраните выданный **токен** — он понадобится как `BOT_TOKEN`.
3. Узнайте свой Telegram ID через [@userinfobot](https://t.me/userinfobot) — понадобится
   для `ALLOWED_USERS` (иначе ботом сможет пользоваться кто угодно).

## 2. Google Таблица и сервисный аккаунт

1. Создайте новую Google Таблицу. Скопируйте её **ID** из URL:
   `https://docs.google.com/spreadsheets/d/ЭТОТ_ID/edit`.
2. Зайдите в [Google Cloud Console](https://console.cloud.google.com/):
   - Создайте проект (или используйте существующий).
   - Включите **Google Sheets API** и **Google Drive API** (APIs & Services → Library).
   - Создайте сервисный аккаунт (APIs & Services → Credentials → Create Credentials →
     Service Account).
   - В сервисном аккаунте создайте ключ формата **JSON** — скачается файл, переименуйте
     его в `credentials.json` и положите в папку проекта.
3. Откройте `credentials.json`, скопируйте поле `client_email`
   (вида `xxx@xxx.iam.gserviceaccount.com`).
4. В Google Таблице нажмите «Настройки доступа» → «Добавить пользователей» → вставьте
   этот email → дайте права **Редактор**.

## 3. Локальный запуск (проверка перед деплоем)

```bash
cd fintrack_bot
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# откройте .env и впишите BOT_TOKEN, GOOGLE_SHEET_ID, ALLOWED_USERS
# credentials.json должен лежать рядом (или укажите путь в GOOGLE_CREDENTIALS_FILE)

python setup_sheet.py   # один раз — создаёт листы, заголовки и формулы долгов/итогов
python main.py           # запускает бота (polling)
```

Напишите боту в Telegram `/start` — должно появиться приветствие.

---

## 4. Бесплатный деплой на Alwaysdata

Alwaysdata — французский хостинг с честным бесплатным тарифом (до 10 активных
процессов), который поддерживает Python 3.8–3.14 и умеет держать процесс запущенным
24/7 через раздел **Services** (демоны с автоперезапуском при падении).

1. Зарегистрируйтесь на [alwaysdata.com](https://www.alwaysdata.com/) (Free план).
2. В панели администратора откройте **SSH** (Advanced → SSH) — включите доступ и
   задайте пароль/ключ.
3. Подключитесь по SSH и загрузите код (через `git clone`, `scp` или `sftp`):
   ```bash
   ssh <ваш_логин>@ssh-<ваш_логин>.alwaysdata.net
   cd ~
   mkdir fintrack_bot && cd fintrack_bot
   # залейте сюда файлы проекта (scp/sftp/git clone)
   ```
4. Создайте виртуальное окружение и поставьте зависимости:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
5. Загрузите `credentials.json` в эту же папку (через sftp) и создайте `.env` с
   вашими значениями (`nano .env`).
6. Проверьте вручную, что бот стартует:
   ```bash
   source venv/bin/activate && python setup_sheet.py
   source venv/bin/activate && python main.py
   ```
   Убедитесь, что бот отвечает в Telegram, затем остановите (`Ctrl+C`).
7. В панели администратора откройте **Advanced → Services** → «Add a service»:
   - **Command**: `/home/<ваш_логин>/fintrack_bot/venv/bin/python3 /home/<ваш_логин>/fintrack_bot/main.py`
   - оставьте автозапуск/мониторинг включённым — Alwaysdata сам перезапустит процесс,
     если он упадёт.
8. Сохраните — бот будет работать в фоне постоянно, без необходимости держать
   компьютер включённым.

> Важно: на Alwaysdata прокси не нужен (в отличие от бесплатного PythonAnywhere,
> где обязателен прокси `http://proxy.server:3128` и периодический перезапуск,
> так как без него procesс не работает как always-on).

## 5. Альтернатива: любой VPS / свой сервер (Linux) через systemd

Если у вас уже есть Linux-сервер (например, бесплатный тариф какого-либо облака),
самый надёжный способ держать бота живым — `systemd`:

```ini
# /etc/systemd/system/fintrack-bot.service
[Unit]
Description=FinTrack Telegram Bot
After=network.target

[Service]
WorkingDirectory=/home/youruser/fintrack_bot
EnvironmentFile=/home/youruser/fintrack_bot/.env
ExecStart=/home/youruser/fintrack_bot/venv/bin/python3 /home/youruser/fintrack_bot/main.py
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now fintrack-bot
sudo systemctl status fintrack-bot     # проверка
journalctl -u fintrack-bot -f          # логи в реальном времени
```

---

## 6. Известные ограничения / особенности реализации

- **`/undo`** очищает содержимое последней строки (а не удаляет саму строку), чтобы
  не сбить выравнивание между левым (Приходы) и правым (Расходы) блоками на листе
  «Работа». Пустая строка в таблице — ожидаемое поведение, при желании можно удалить
  её вручную в Google Sheets.
- `/undo` и `/edit` работают только для **последней добавленной ботом записи для
  конкретного пользователя** и хранятся в `last_actions.json` рядом с ботом (не
  зависят от перезапуска бота).
- Вместо устаревшей `oauth2client` (упомянутой в исходном ТЗ) используется
  современная и поддерживаемая `google-auth` — она полностью совместима с `gspread`
  и рекомендована самим Google.
- Формулы на листах «Долги поставщикам» и «Итоги» — стандартные функции Google
  Sheets (`UNIQUE`, `FILTER`, `SUMIFS`, `SUMPRODUCT`); лист «Итоги» считает только
  **текущий месяц** — чтобы посмотреть другой, скопируйте строку 2 ниже и замените
  дату в столбце A на нужный `ММ.ГГГГ`.

## 7. Что делать, если бот "завис"

Команды `/start`, `/today`, `/month`, `/debts`, `/undo`, `/edit` всегда сбрасывают
текущий диалог (FSM), так что зависший на середине ввода бот чинится одной командой
`/start`.
