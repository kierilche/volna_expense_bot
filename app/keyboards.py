from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

from app.reference_data import BRANCHES


def main_menu_keyboard(is_superadmin: bool = False):
    keyboard = [
        [KeyboardButton(text="Добавить расход")],
        [KeyboardButton(text="Помощь")],
    ]

    if is_superadmin:
        keyboard.append([KeyboardButton(text="Управление категориями")])

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
    )


def target_keyboard():
    keyboard = []
    row = []

    for branch in BRANCHES:
        row.append(KeyboardButton(text=branch))
        if len(row) == 2:
            keyboard.append(row)
            row = []

    if row:
        keyboard.append(row)

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def yes_no_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Да"), KeyboardButton(text="Нет")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def confirmation_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Подтвердить"), KeyboardButton(text="Отмена")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def category_management_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Список категорий")],
            [KeyboardButton(text="Добавить категорию")],
            [KeyboardButton(text="Удалить категорию")],
            [KeyboardButton(text="Список подкатегорий")],
            [KeyboardButton(text="Добавить подкатегорию")],
            [KeyboardButton(text="Удалить подкатегорию")],
            [KeyboardButton(text="Назад в меню")],
        ],
        resize_keyboard=True,
    )
