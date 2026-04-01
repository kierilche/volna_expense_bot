from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, ReplyKeyboardRemove

from app.access import is_superadmin
from app.categories import detect_category
from app.config import GOOGLE_DRIVE_RECEIPTS_FOLDER_ID
from app.drive import upload_receipt_bytes
from app.keyboards import (
    category_management_keyboard,
    confirmation_keyboard,
    main_menu_keyboard,
    target_keyboard,
    yes_no_keyboard,
)
from app.reference_data import BRANCHES
from app.sheets import (
    add_category,
    add_expense,
    add_subcategory,
    delete_category,
    delete_subcategory,
    get_active_categories,
    list_categories_with_subcategories,
)
from app.states import CategoryManagementStates, ExpenseStates
from app.subcategory import detect_subcategory

router = Router()


def user_is_superadmin(message: Message) -> bool:
    return bool(message.from_user and is_superadmin(message.from_user.id))


def user_menu_keyboard(message: Message):
    return main_menu_keyboard(is_superadmin=user_is_superadmin(message))


def build_draft_text(data: dict) -> str:
    amount = data.get("amount")
    description = data.get("description")
    target = data.get("target")
    category = data.get("category")
    subcategory = data.get("subcategory")
    source = data.get("source", "manual")

    receipt_path = data.get("receipt_path", "")
    pending_receipt_file_id = data.get("pending_receipt_file_id", "")

    receipt_status = "да" if receipt_path or pending_receipt_file_id else "нет"

    return (
        f"Проверь данные:\n"
        f"Сумма: {amount}\n"
        f"Описание: {description}\n"
        f"Филиал: {target}\n"
        f"Категория: {category}\n"
        f"Подкатегория: {subcategory}\n"
        f"Источник: {source}\n"
        f"Чек: {receipt_status}"
    )


def build_categories_text() -> str:
    categories = get_active_categories()

    if not categories:
        return "Активных категорий пока нет."

    lines = ["Категории:"]
    for category in categories:
        lines.append(f"• {category}")

    return "\n".join(lines)


def build_subcategories_text() -> str:
    categories_with_subcategories = list_categories_with_subcategories()
    lines = []

    for category, subcategories in categories_with_subcategories.items():
        if subcategories:
            lines.append(f"{category}: {', '.join(subcategories)}")
        else:
            lines.append(f"{category}: Без подкатегорий")

    if not lines:
        return "Активных подкатегорий пока нет."

    return "Подкатегории:\n" + "\n".join(lines)


def parse_category_subcategory_input(text: str) -> tuple[str, str] | None:
    raw_text = (text or "").strip()
    if "|" not in raw_text:
        return None

    category, subcategory = [part.strip() for part in raw_text.split("|", maxsplit=1)]
    if not category or not subcategory:
        return None

    return category, subcategory


@router.message(CommandStart())
async def start_handler(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Привет. Я бот для учета расходов.",
        reply_markup=user_menu_keyboard(message),
    )


@router.message(lambda message: message.text == "Помощь")
async def help_handler(message: Message, state: FSMContext):
    await state.clear()

    help_text = (
        "Есть 2 варианта:\n\n"
        "1. Нажми 'Добавить расход' — и я проведу тебя по шагам\n"
        "2. Или просто напиши: 1000 салфетки\n\n"
        "После этого я попрошу выбрать филиал и спрошу про чек."
    )

    if user_is_superadmin(message):
        help_text += "\n\nДля управления категориями используй кнопку 'Управление категориями'."

    await message.answer(
        help_text,
        reply_markup=user_menu_keyboard(message),
    )


@router.message(lambda message: message.text == "Назад в меню")
async def back_to_menu_handler(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Главное меню.",
        reply_markup=user_menu_keyboard(message),
    )


@router.message(lambda message: message.text == "Управление категориями")
async def category_management_menu(message: Message, state: FSMContext):
    if not user_is_superadmin(message):
        await message.answer(
            "Эта функция доступна только супер-админу.",
            reply_markup=user_menu_keyboard(message),
        )
        return

    await state.clear()
    await message.answer(
        "Выбери действие с категориями и подкатегориями.",
        reply_markup=category_management_keyboard(),
    )


@router.message(lambda message: message.text == "Список категорий")
async def show_categories_handler(message: Message):
    if not user_is_superadmin(message):
        await message.answer(
            "Эта функция доступна только супер-админу.",
            reply_markup=user_menu_keyboard(message),
        )
        return

    await message.answer(
        build_categories_text(),
        reply_markup=category_management_keyboard(),
    )


@router.message(lambda message: message.text == "Список подкатегорий")
async def show_subcategories_handler(message: Message):
    if not user_is_superadmin(message):
        await message.answer(
            "Эта функция доступна только супер-админу.",
            reply_markup=user_menu_keyboard(message),
        )
        return

    await message.answer(
        build_subcategories_text(),
        reply_markup=category_management_keyboard(),
    )


@router.message(lambda message: message.text == "Добавить категорию")
async def add_category_start(message: Message, state: FSMContext):
    if not user_is_superadmin(message):
        await message.answer(
            "Эта функция доступна только супер-админу.",
            reply_markup=user_menu_keyboard(message),
        )
        return

    await state.set_state(CategoryManagementStates.waiting_for_new_category)
    await message.answer(
        "Введи название новой категории.",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(CategoryManagementStates.waiting_for_new_category)
async def add_category_finish(message: Message, state: FSMContext):
    if not user_is_superadmin(message):
        await state.clear()
        await message.answer(
            "Эта функция доступна только супер-админу.",
            reply_markup=user_menu_keyboard(message),
        )
        return

    category_name = (message.text or "").strip()
    if not category_name:
        await message.answer("Название категории не должно быть пустым.")
        return

    if not add_category(category_name):
        await message.answer(
            "Не удалось добавить категорию. Возможно, она уже существует.",
        )
        return

    await state.clear()
    await message.answer(
        f"Категория '{category_name}' добавлена.",
        reply_markup=category_management_keyboard(),
    )


@router.message(lambda message: message.text == "Удалить категорию")
async def delete_category_start(message: Message, state: FSMContext):
    if not user_is_superadmin(message):
        await message.answer(
            "Эта функция доступна только супер-админу.",
            reply_markup=user_menu_keyboard(message),
        )
        return

    await state.set_state(CategoryManagementStates.waiting_for_category_to_delete)
    await message.answer(
        "Введи название категории для удаления.",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(CategoryManagementStates.waiting_for_category_to_delete)
async def delete_category_finish(message: Message, state: FSMContext):
    if not user_is_superadmin(message):
        await state.clear()
        await message.answer(
            "Эта функция доступна только супер-админу.",
            reply_markup=user_menu_keyboard(message),
        )
        return

    category_name = (message.text or "").strip()
    if not category_name:
        await message.answer("Название категории не должно быть пустым.")
        return

    if not delete_category(category_name):
        await message.answer("Категория не найдена.")
        return

    await state.clear()
    await message.answer(
        f"Категория '{category_name}' удалена.",
        reply_markup=category_management_keyboard(),
    )


@router.message(lambda message: message.text == "Добавить подкатегорию")
async def add_subcategory_start(message: Message, state: FSMContext):
    if not user_is_superadmin(message):
        await message.answer(
            "Эта функция доступна только супер-админу.",
            reply_markup=user_menu_keyboard(message),
        )
        return

    await state.set_state(CategoryManagementStates.waiting_for_new_subcategory)
    await message.answer(
        "Введи в формате: Категория | Подкатегория",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(CategoryManagementStates.waiting_for_new_subcategory)
async def add_subcategory_finish(message: Message, state: FSMContext):
    if not user_is_superadmin(message):
        await state.clear()
        await message.answer(
            "Эта функция доступна только супер-админу.",
            reply_markup=user_menu_keyboard(message),
        )
        return

    parsed_value = parse_category_subcategory_input(message.text or "")
    if parsed_value is None:
        await message.answer("Используй формат: Категория | Подкатегория")
        return

    category_name, subcategory_name = parsed_value

    if not add_subcategory(category_name, subcategory_name):
        await message.answer(
            "Не удалось добавить подкатегорию. Проверь категорию и убедись, что такой подкатегории ещё нет.",
        )
        return

    await state.clear()
    await message.answer(
        f"Подкатегория '{subcategory_name}' добавлена в '{category_name}'.",
        reply_markup=category_management_keyboard(),
    )


@router.message(lambda message: message.text == "Удалить подкатегорию")
async def delete_subcategory_start(message: Message, state: FSMContext):
    if not user_is_superadmin(message):
        await message.answer(
            "Эта функция доступна только супер-админу.",
            reply_markup=user_menu_keyboard(message),
        )
        return

    await state.set_state(CategoryManagementStates.waiting_for_subcategory_to_delete)
    await message.answer(
        "Введи в формате: Категория | Подкатегория",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(CategoryManagementStates.waiting_for_subcategory_to_delete)
async def delete_subcategory_finish(message: Message, state: FSMContext):
    if not user_is_superadmin(message):
        await state.clear()
        await message.answer(
            "Эта функция доступна только супер-админу.",
            reply_markup=user_menu_keyboard(message),
        )
        return

    parsed_value = parse_category_subcategory_input(message.text or "")
    if parsed_value is None:
        await message.answer("Используй формат: Категория | Подкатегория")
        return

    category_name, subcategory_name = parsed_value

    if not delete_subcategory(category_name, subcategory_name):
        await message.answer("Такая подкатегория не найдена.")
        return

    await state.clear()
    await message.answer(
        f"Подкатегория '{subcategory_name}' удалена из '{category_name}'.",
        reply_markup=category_management_keyboard(),
    )


@router.message(lambda message: message.text == "Добавить расход")
async def add_expense_start(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(ExpenseStates.waiting_for_amount)
    await message.answer(
        "Введите сумму расхода",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(ExpenseStates.waiting_for_amount)
async def process_amount(message: Message, state: FSMContext):
    text = (message.text or "").replace(",", ".").strip()

    try:
        amount = float(text)
    except ValueError:
        await message.answer("Сумма должна быть числом. Например: 1000")
        return

    await state.update_data(amount=amount)
    await state.set_state(ExpenseStates.waiting_for_description)
    await message.answer("Введите описание расхода")


@router.message(ExpenseStates.waiting_for_description)
async def process_description(message: Message, state: FSMContext):
    description = (message.text or "").strip()

    if not description:
        await message.answer("Описание не должно быть пустым")
        return

    await state.update_data(description=description)
    await state.set_state(ExpenseStates.waiting_for_target)
    await message.answer(
        "Выберите филиал",
        reply_markup=target_keyboard(),
    )


@router.message(ExpenseStates.waiting_for_target)
async def process_target(message: Message, state: FSMContext):
    target = (message.text or "").strip()

    if target not in BRANCHES:
        await message.answer(
            "Выбери филиал кнопкой ниже",
            reply_markup=target_keyboard(),
        )
        return

    data = await state.get_data()
    description = data["description"]
    category = detect_category(description)
    subcategory = detect_subcategory(category, description)

    await state.update_data(
        target=target,
        category=category,
        subcategory=subcategory,
        source="manual",
    )
    await state.set_state(ExpenseStates.waiting_for_receipt_decision)

    await message.answer(
        "Приложить чек?",
        reply_markup=yes_no_keyboard(),
    )


@router.message(ExpenseStates.waiting_for_receipt_decision)
async def process_receipt_decision(message: Message, state: FSMContext):
    answer = (message.text or "").strip()

    if answer == "Да":
        await state.set_state(ExpenseStates.waiting_for_receipt_photo)
        await message.answer(
            "Отправь фото чека",
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    if answer == "Нет":
        await state.update_data(
            receipt_path="",
            pending_receipt_file_id="",
            pending_receipt_unique_id="",
            source="manual",
        )
        await state.set_state(ExpenseStates.waiting_for_confirmation)

        data = await state.get_data()
        await message.answer(
            build_draft_text(data),
            reply_markup=confirmation_keyboard(),
        )
        return

    await message.answer(
        "Нажми кнопку: Да или Нет",
        reply_markup=yes_no_keyboard(),
    )


@router.message(ExpenseStates.waiting_for_receipt_photo, lambda message: message.photo)
async def process_receipt_photo(message: Message, state: FSMContext):
    if not message.photo:
        await message.answer("Отправь именно фото чека")
        return

    photo = message.photo[-1]

    await state.update_data(
        pending_receipt_file_id=photo.file_id,
        pending_receipt_unique_id=photo.file_unique_id,
        receipt_path="",
        source="photo",
    )
    await state.set_state(ExpenseStates.waiting_for_confirmation)

    data = await state.get_data()

    await message.answer(
        f"Фото чека получено.\n\n{build_draft_text(data)}",
        reply_markup=confirmation_keyboard(),
    )


@router.message(ExpenseStates.waiting_for_receipt_photo)
async def process_receipt_photo_invalid(message: Message):
    await message.answer("Отправь именно фото чека")


@router.message(ExpenseStates.waiting_for_confirmation)
async def process_confirmation(message: Message, state: FSMContext):
    answer = (message.text or "").strip()

    if answer == "Подтвердить":
        data = await state.get_data()

        receipt_path = data.get("receipt_path", "")
        pending_receipt_file_id = data.get("pending_receipt_file_id", "")

        if pending_receipt_file_id and not receipt_path:
            try:
                if message.bot is None:
                    raise ValueError("Бот недоступен")

                if message.from_user is None:
                    raise ValueError("Пользователь не определён")

                file = await message.bot.get_file(pending_receipt_file_id)

                if not file.file_path:
                    raise ValueError("Не удалось получить путь к файлу чека")

                downloaded = await message.bot.download_file(file.file_path)
                if downloaded is None:
                    raise ValueError("Не удалось скачать файл чека")

                file_content = downloaded.read()

                _, file_link = upload_receipt_bytes(
                    file_bytes=file_content,
                    user_id=message.from_user.id,
                    parent_folder_id=GOOGLE_DRIVE_RECEIPTS_FOLDER_ID,
                )

                receipt_path = file_link

            except Exception as error:
                print("DRIVE ERROR:", repr(error))
                receipt_path = ""

        if message.from_user is None:
            await message.answer(
                "Ошибка: не удалось определить пользователя.",
                reply_markup=user_menu_keyboard(message),
            )
            await state.clear()
            return

        add_expense(
            username=message.from_user.username,
            user_id=message.from_user.id,
            amount=data["amount"],
            description=data["description"],
            target=data["target"],
            category=data["category"],
            subcategory=data["subcategory"],
            source=data.get("source", "manual"),
            receipt_path=receipt_path,
        )

        await state.clear()

        if pending_receipt_file_id and not receipt_path:
            await message.answer(
                "Расход сохранён. Чек не удалось загрузить в Google Drive.",
                reply_markup=user_menu_keyboard(message),
            )
            return

        await message.answer(
            "Расход сохранён.",
            reply_markup=user_menu_keyboard(message),
        )
        return

    if answer == "Отмена":
        await state.clear()
        await message.answer(
            "Операция отменена.",
            reply_markup=user_menu_keyboard(message),
        )
        return

    await message.answer(
        "Нажми: Подтвердить или Отмена",
        reply_markup=confirmation_keyboard(),
    )


@router.message()
async def quick_expense_handler(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state is not None:
        return

    text = (message.text or "").strip()
    parts = text.split()

    try:
        amount = float(parts[0].replace(",", "."))
    except (ValueError, IndexError):
        await message.answer(
            "Нажми 'Добавить расход' для пошагового ввода\n"
            "или напиши быстро, например:\n"
            "1000 салфетки",
            reply_markup=user_menu_keyboard(message),
        )
        return

    description = " ".join(parts[1:]).strip()

    if not description:
        await message.answer("Добавь описание после суммы")
        return

    await state.update_data(amount=amount, description=description)
    await state.set_state(ExpenseStates.waiting_for_target)

    await message.answer(
        f"Сумма: {amount}\n"
        f"Описание: {description}\n\n"
        f"Выбери филиал",
        reply_markup=target_keyboard(),
    )
