from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/drive.file"]

flow = InstalledAppFlow.from_client_secrets_file(
    "credentials_oauth.json",
    SCOPES,
)

creds = flow.run_local_server(
    host="localhost",
    port=8080,
    open_browser=True,
)

with open("token_drive.json", "w", encoding="utf-8") as token:
    token.write(creds.to_json())

print("OK: token_drive.json создан")