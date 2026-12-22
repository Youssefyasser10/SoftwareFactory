
import os
import io

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload, MediaIoBaseDownload

SCOPES = ["https://www.googleapis.com/auth/drive.file"]

credentials = Credentials(
    token=None,
    refresh_token=os.environ["GOOGLE_DRIVE_REFRESH_TOKEN"],
    token_uri="https://oauth2.googleapis.com/token",
    client_id=os.environ["GOOGLE_DRIVE_CLIENT_ID"],
    client_secret=os.environ["GOOGLE_DRIVE_CLIENT_SECRET"],
    scopes=SCOPES,
)

service = build("drive", "v3", credentials=credentials)

folder_id = os.environ["GOOGLE_DRIVE_FOLDER_ID"]

print("\n1. Checking Google Drive connection...")

folder = service.files().get(
    fileId=folder_id,
    fields="id,name,mimeType,trashed"
).execute()

assert folder["mimeType"] == "application/vnd.google-apps.folder"
assert not folder.get("trashed", False)

print("SUCCESS: Folder:", folder["name"])

print("\n2. Preparing test file...")

filename = "momken_full_test.txt"
content = "MOMKEN BARAMEGY - Full Google Drive Test"

print("\n3. Uploading file...")

media = MediaIoBaseUpload(
    io.BytesIO(content.encode("utf-8")),
    mimetype="text/plain",
    resumable=True,
)

uploaded = service.files().create(
    body={
        "name": filename,
        "parents": [folder_id],
    },
    media_body=media,
    fields="id,name,parents",
).execute()

file_id = uploaded["id"]

print("SUCCESS: Upload completed.")
print("File ID:", file_id)

try:
    print("\n4. Verifying uploaded file...")

    check = service.files().get(
        fileId=file_id,
        fields="id,name,parents,trashed",
    ).execute()

    assert folder_id in check.get("parents", [])
    assert not check.get("trashed", False)

    print("SUCCESS: File exists in the correct folder.")

    print("\n5. Downloading file...")

    request = service.files().get_media(fileId=file_id)
    downloaded = io.BytesIO()

    downloader = MediaIoBaseDownload(downloaded, request)

    done = False
    while not done:
        _, done = downloader.next_chunk()

    downloaded_content = downloaded.getvalue().decode("utf-8")

    assert downloaded_content == content

    print("SUCCESS: Download and content verification completed.")

finally:
    print("\n6. Deleting test file...")

    service.files().delete(fileId=file_id).execute()

    print("SUCCESS: Test file deleted.")

print("\nALL TESTS PASSED!")
