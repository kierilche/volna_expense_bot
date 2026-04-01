import io
import os
from datetime import datetime

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload

SCOPES = ["https://www.googleapis.com/auth/drive.file"]

OAUTH_CREDENTIALS_FILE = "credentials_oauth.json"
OAUTH_TOKEN_FILE = "token_drive.json"


def get_drive_service():
    creds = None

    if os.path.exists(OAUTH_TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(OAUTH_TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                OAUTH_CREDENTIALS_FILE,
                SCOPES,
            )
            creds = flow.run_local_server(port=0)

        with open(OAUTH_TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    return build("drive", "v3", credentials=creds)


def get_or_create_date_folder(parent_folder_id: str, date_str: str) -> str:
    service = get_drive_service()

    query = (
        f"'{parent_folder_id}' in parents and "
        f"name = '{date_str}' and "
        f"mimeType = 'application/vnd.google-apps.folder' and "
        f"trashed = false"
    )

    response = service.files().list(
        q=query,
        fields="files(id, name)",
    ).execute()

    files = response.get("files", [])
    if files:
        return files[0]["id"]

    file_metadata = {
        "name": date_str,
        "mimeType": "application/vnd.google-apps.folder",
        "parents": [parent_folder_id],
    }

    folder = service.files().create(
        body=file_metadata,
        fields="id",
    ).execute()

    return folder["id"]


def upload_receipt_bytes(file_bytes: bytes, user_id: int, parent_folder_id: str) -> tuple[str, str]:
    service = get_drive_service()

    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%Y%m%d_%H%M%S")

    date_folder_id = get_or_create_date_folder(parent_folder_id, date_str)

    filename = f"{time_str}_{user_id}.jpg"

    media = MediaIoBaseUpload(
        io.BytesIO(file_bytes),
        mimetype="image/jpeg",
        resumable=False,
    )

    file_metadata = {
        "name": filename,
        "parents": [date_folder_id],
    }

    uploaded_file = service.files().create(
        body=file_metadata,
        media_body=media,
        fields="id, webViewLink",
    ).execute()

    file_id = uploaded_file["id"]

    service.permissions().create(
        fileId=file_id,
        body={"type": "anyone", "role": "reader"},
    ).execute()

    file_data = service.files().get(
        fileId=file_id,
        fields="webViewLink",
    ).execute()

    return file_id, file_data["webViewLink"]