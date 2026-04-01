import re


def parse_expense_message(text: str):
    """
    Формат:
    1000 салфетки север

    -> {
        "amount": 1000.0,
        "description": "салфетки",
        "studio": "север"
    }
    """
    match = re.match(r"^\s*(\d+(?:[.,]\d+)?)\s+(.+)$", text.strip())
    if not match:
        return None

    amount = float(match.group(1).replace(",", "."))
    rest = match.group(2).strip()

    parts = rest.split()

    if len(parts) < 2:
        return None

    studio = parts[-1]
    description = " ".join(parts[:-1])

    return {
        "amount": amount,
        "description": description,
        "studio": studio,
    }