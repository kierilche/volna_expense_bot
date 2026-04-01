from datetime import datetime

import gspread
from google.oauth2.service_account import Credentials
from gspread import Spreadsheet, Worksheet

from app.config import settings
from app.reference_data import DEFAULT_CATEGORIES, DEFAULT_SUBCATEGORIES

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

EXPENSE_HEADERS = [
    "Дата",
    "Время",
    "Username",
    "User ID",
    "Сумма",
    "Описание",
    "Филиал",
    "Категория",
    "Подкатегория",
    "Источник",
    "Ссылка на чек",
]

SETTINGS_CATEGORIES_SHEET = "Settings_Categories"
SETTINGS_CATEGORIES_HEADERS = ["Category", "Subcategory", "IsActive"]

creds = Credentials.from_service_account_file(
    settings.google_credentials_path,
    scopes=SCOPES,
)

client = gspread.authorize(creds)


def get_spreadsheet() -> Spreadsheet:
    return client.open(settings.google_sheet_name)


def _normalize(value: str) -> str:
    return (value or "").strip()


def _comparison_key(value: str) -> str:
    return _normalize(value).lower()


def _is_truthy(value: str) -> bool:
    return _normalize(value).lower() in {"true", "1", "yes", "y", "да"}


def get_expenses_sheet() -> Worksheet:
    spreadsheet = get_spreadsheet()
    worksheet = spreadsheet.sheet1
    ensure_expenses_headers(worksheet)
    return worksheet


def ensure_expenses_headers(worksheet: Worksheet | None = None) -> None:
    worksheet = worksheet or get_spreadsheet().sheet1
    header_row = worksheet.row_values(1)

    if header_row[: len(EXPENSE_HEADERS)] != EXPENSE_HEADERS:
        worksheet.update("A1:K1", [EXPENSE_HEADERS])


def get_settings_categories_sheet() -> Worksheet:
    spreadsheet = get_spreadsheet()

    try:
        worksheet = spreadsheet.worksheet(SETTINGS_CATEGORIES_SHEET)
    except gspread.WorksheetNotFound:
        worksheet = spreadsheet.add_worksheet(
            title=SETTINGS_CATEGORIES_SHEET,
            rows=200,
            cols=3,
        )

    ensure_settings_categories_sheet(worksheet)
    return worksheet


def ensure_settings_categories_sheet(worksheet: Worksheet | None = None) -> None:
    worksheet = worksheet or get_settings_categories_sheet()
    header_row = worksheet.row_values(1)

    if header_row[: len(SETTINGS_CATEGORIES_HEADERS)] != SETTINGS_CATEGORIES_HEADERS:
        worksheet.update("A1:C1", [SETTINGS_CATEGORIES_HEADERS])

    existing_rows = worksheet.get_all_values()[1:]
    has_data = any(any(_normalize(cell) for cell in row) for row in existing_rows)

    if has_data:
        return

    rows_to_append = []
    for category in DEFAULT_CATEGORIES:
        rows_to_append.append([category, "", "TRUE"])
        for subcategory in DEFAULT_SUBCATEGORIES.get(category, []):
            rows_to_append.append([category, subcategory, "TRUE"])

    if rows_to_append:
        worksheet.append_rows(rows_to_append, value_input_option="USER_ENTERED")


def get_category_settings_rows() -> list[dict[str, str]]:
    worksheet = get_settings_categories_sheet()
    rows = worksheet.get_all_records(expected_headers=SETTINGS_CATEGORIES_HEADERS)

    normalized_rows = []
    for row in rows:
        category = _normalize(str(row.get("Category", "")))
        subcategory = _normalize(str(row.get("Subcategory", "")))
        is_active = _normalize(str(row.get("IsActive", "")))

        if not category:
            continue

        normalized_rows.append(
            {
                "category": category,
                "subcategory": subcategory,
                "is_active": is_active,
            }
        )

    return normalized_rows


def get_active_categories() -> list[str]:
    seen = set()
    categories = []

    for row in get_category_settings_rows():
        if not _is_truthy(row["is_active"]):
            continue

        category = row["category"]
        if category in seen:
            continue

        seen.add(category)
        categories.append(category)

    return categories


def get_active_subcategories() -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}

    for row in get_category_settings_rows():
        if not _is_truthy(row["is_active"]):
            continue

        category = row["category"]
        subcategory = row["subcategory"]

        result.setdefault(category, [])

        if subcategory:
            result[category].append(subcategory)

    return result


def list_categories_with_subcategories() -> dict[str, list[str]]:
    categories = get_active_categories()
    subcategories = get_active_subcategories()

    return {
        category: subcategories.get(category, [])
        for category in categories
    }


def category_exists(category: str) -> bool:
    category_key = _comparison_key(category)
    return any(_comparison_key(existing) == category_key for existing in get_active_categories())


def _resolve_category_name(category: str) -> str | None:
    category_key = _comparison_key(category)

    for existing in get_active_categories():
        if _comparison_key(existing) == category_key:
            return existing

    return None


def add_category(category: str) -> bool:
    normalized_category = _normalize(category)
    if not normalized_category or category_exists(normalized_category):
        return False

    worksheet = get_settings_categories_sheet()
    worksheet.append_row(
        [normalized_category, "", "TRUE"],
        value_input_option="USER_ENTERED",
    )
    return True


def delete_category(category: str) -> bool:
    category_key = _comparison_key(category)
    worksheet = get_settings_categories_sheet()
    rows = worksheet.get_all_values()

    row_indexes_to_delete = []
    for index, row in enumerate(rows[1:], start=2):
        row_category = row[0] if len(row) > 0 else ""
        if _comparison_key(row_category) == category_key:
            row_indexes_to_delete.append(index)

    if not row_indexes_to_delete:
        return False

    for row_index in reversed(row_indexes_to_delete):
        worksheet.delete_rows(row_index)

    return True


def add_subcategory(category: str, subcategory: str) -> bool:
    normalized_category = _normalize(category)
    normalized_subcategory = _normalize(subcategory)
    resolved_category = _resolve_category_name(normalized_category)

    if (
        not resolved_category
        or not normalized_subcategory
    ):
        return False

    active_subcategories = get_active_subcategories()
    for existing_subcategory in active_subcategories.get(resolved_category, []):
        if _comparison_key(existing_subcategory) == _comparison_key(normalized_subcategory):
            return False

    worksheet = get_settings_categories_sheet()
    worksheet.append_row(
        [resolved_category, normalized_subcategory, "TRUE"],
        value_input_option="USER_ENTERED",
    )
    return True


def delete_subcategory(category: str, subcategory: str) -> bool:
    category_key = _comparison_key(category)
    subcategory_key = _comparison_key(subcategory)
    worksheet = get_settings_categories_sheet()
    rows = worksheet.get_all_values()

    for index, row in enumerate(rows[1:], start=2):
        row_category = row[0] if len(row) > 0 else ""
        row_subcategory = row[1] if len(row) > 1 else ""

        if _comparison_key(row_category) == category_key and _comparison_key(row_subcategory) == subcategory_key:
            worksheet.delete_rows(index)
            return True

    return False


def add_expense(
    username: str | None,
    user_id: int,
    amount: float,
    description: str,
    target: str,
    category: str,
    subcategory: str,
    source: str,
    receipt_path: str,
) -> None:
    worksheet = get_expenses_sheet()
    now = datetime.now()

    worksheet.append_row(
        [
            now.strftime("%Y-%m-%d"),
            now.strftime("%H:%M:%S"),
            username or "",
            str(user_id),
            amount,
            description,
            target,
            category,
            subcategory,
            source,
            receipt_path,
        ],
        value_input_option="USER_ENTERED",
    )
