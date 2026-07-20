from aiogram.fsm.state import State, StatesGroup


class EntryFSM(StatesGroup):
    """Состояния для добавления новой записи (расход/приход)."""
    choosing_destination = State()      # Семья / Работа / Поставщики / Клиенты
    choosing_work_type = State()        # Приход или Расход (для Работы)
    choosing_debt_type = State()        # Приход(долг)/Расход(оплата) для Поставщиков и Клиентов
    choosing_category = State()         # выбор категории (Семья / Работа-расход)
    entering_custom_category = State()  # ввод своей категории
    entering_name = State()             # имя поставщика/клиента
    entering_description = State()      # описание (можно пропустить)
    choosing_date = State()             # сегодня / другая дата
    entering_custom_date = State()      # ввод даты вручную


class EditFSM(StatesGroup):
    """Состояния для команды /edit."""
    choosing_field = State()      # что редактируем: сумма/категория/описание
    entering_new_value = State()  # новое значение
