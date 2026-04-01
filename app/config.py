import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


def _require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"Не задана обязательная переменная окружения: {name}")
    return value


@dataclass
class Settings:
    bot_token: str
    superadmin_id: int
    google_sheet_name: str
    google_credentials_path: str
    google_drive_receipts_folder_id: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            bot_token=_require_env("BOT_TOKEN"),
            superadmin_id=int(_require_env("SUPERADMIN_ID")),
            google_sheet_name=_require_env("GOOGLE_SHEET_NAME"),
            google_credentials_path=_require_env("GOOGLE_CREDENTIALS_PATH"),
            google_drive_receipts_folder_id=_require_env("GOOGLE_DRIVE_RECEIPTS_FOLDER_ID"),
        )


settings = Settings.from_env()

# Старый формат — для обратной совместимости
BOT_TOKEN = settings.bot_token
SUPERADMIN_ID = settings.superadmin_id
GOOGLE_SHEET_NAME = settings.google_sheet_name
GOOGLE_CREDENTIALS_PATH = settings.google_credentials_path
GOOGLE_DRIVE_RECEIPTS_FOLDER_ID = settings.google_drive_receipts_folder_id