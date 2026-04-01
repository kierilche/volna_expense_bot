from app.reference_data import CATEGORY_KEYWORDS, DEFAULT_CATEGORIES
from app.sheets import get_active_categories, get_active_subcategories


def _normalize(text: str) -> str:
    return (text or "").strip().lower()


def detect_category(description: str) -> str:
    normalized_description = _normalize(description)
    active_categories = get_active_categories()
    active_subcategories = get_active_subcategories()

    if not active_categories:
        active_categories = DEFAULT_CATEGORIES.copy()

    for category in active_categories:
        for subcategory in active_subcategories.get(category, []):
            if _normalize(subcategory) in normalized_description:
                return category

    for category in active_categories:
        for keyword in CATEGORY_KEYWORDS.get(category, []):
            if _normalize(keyword) in normalized_description:
                return category

    if "Расходники" in active_categories:
        return "Расходники"

    return active_categories[0]
