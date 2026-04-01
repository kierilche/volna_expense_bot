# Volna Expense Bot

Telegram-бот для учета расходов студии.

## Что умеет

- принимает расход через пошаговый сценарий или быстрым сообщением
- определяет категорию и подкатегорию автоматически
- записывает расходы в Google Sheets
- сохраняет чеки в Google Drive
- разделяет права `админ` и `супер-админ`
- позволяет супер-админу управлять категориями и подкатегориями

## Стек

- Python
- aiogram
- Google Sheets API
- Google Drive API

## Настройка

1. Создайте и заполните `.env` по примеру из `.env.example`
2. Установите зависимости:

```bash
pip install -r requirements.txt
```

3. Убедитесь, что сервисный аккаунт имеет доступ к Google Sheets
4. Убедитесь, что OAuth для Google Drive настроен локально
5. Запустите бота:

```bash
python3 main.py
```

## Переменные окружения

- `BOT_TOKEN`
- `SUPERADMIN_ID`
- `GOOGLE_SHEET_NAME`
- `GOOGLE_CREDENTIALS_PATH`
- `GOOGLE_DRIVE_RECEIPTS_FOLDER_ID`
- `OCR_LANG`

## Google Sheets

Основной лист расходов содержит колонки:

- Дата
- Время
- Username
- User ID
- Сумма
- Описание
- Филиал
- Категория
- Подкатегория
- Источник
- Ссылка на чек

Дополнительный лист:

- `Settings_Categories`

Структура `Settings_Categories`:

- `Category`
- `Subcategory`
- `IsActive`
