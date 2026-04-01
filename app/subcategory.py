from app.reference_data import SUBCATEGORY_KEYWORDS
from app.sheets import get_active_subcategories

DEFAULT_SUBCATEGORY = "Без подкатегории"


def _normalize(text: str) -> str:
    return (text or "").strip().lower()


def detect_subcategory(category: str, description: str) -> str:
    normalized_category = (category or "").strip()
    normalized_description = _normalize(description)

    if not normalized_category or not normalized_description:
        return DEFAULT_SUBCATEGORY

    active_subcategories = get_active_subcategories()
    category_subcategories = active_subcategories.get(normalized_category, [])

    keyword_rules = SUBCATEGORY_KEYWORDS.get(normalized_category, {})

    for subcategory in category_subcategories:
        subcategory_text = _normalize(subcategory)
        if subcategory_text and subcategory_text in normalized_description:
            return subcategory

        for keyword in keyword_rules.get(subcategory, []):
            if _normalize(keyword) in normalized_description:
                return subcategory

    return DEFAULT_SUBCATEGORY
