import re
import pytesseract
from PIL import Image


def extract_text_from_image(image_path: str) -> str:
    try:
        image = Image.open(image_path)
        text = pytesseract.image_to_string(image, lang="eng")
        return text
    except Exception as e:
        print(f"OCR error: {e}")
        return ""


def _to_float(value: str):
    try:
        return float(value.replace(",", "."))
    except Exception:
        return None


def extract_amount_from_text(text: str):
    if not text:
        return None

    # ищем все денежные значения
    matches = re.findall(r"\d+[.,]\d{2}", text)

    values = []

    for m in matches:
        val = _to_float(m)
        if val is None:
            continue

        # фильтр мусора
        if val < 50:
            continue

        if val > 50000:
            continue

        values.append(val)

    if not values:
        return None

    # сортируем
    values.sort()

    # берём одно из самых больших, но не максимальное (чтобы не словить мусор)
    if len(values) >= 2:
        return values[-2]

    return values[-1]