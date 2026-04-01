from app.config import SUPERADMIN_ID


def is_superadmin(user_id: int) -> bool:
    return user_id == SUPERADMIN_ID