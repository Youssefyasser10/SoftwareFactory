import os
import re
import tempfile
from io import BytesIO
import logging

logger = logging.getLogger(__name__)
from django.conf import settings
from django.core.files import File
from django.core.files.storage import Storage
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload, MediaIoBaseDownload


@deconstructible
class GoogleDriveStorage(Storage):

    def __init__(self):
        self.local_storage = FileSystemStorage(
            location=settings.MEDIA_ROOT,
            base_url=settings.MEDIA_URL,
        )

    def _use_local_storage(self):
        return settings.DEBUG

    def _service(self):
        required_settings = {
            "GOOGLE_DRIVE_CLIENT_ID": getattr(
                settings, "GOOGLE_DRIVE_CLIENT_ID", ""
            ),
            "GOOGLE_DRIVE_CLIENT_SECRET": getattr(
                settings, "GOOGLE_DRIVE_CLIENT_SECRET", ""
            ),
            "GOOGLE_DRIVE_REFRESH_TOKEN": getattr(
                settings, "GOOGLE_DRIVE_REFRESH_TOKEN", ""
            ),
            "GOOGLE_DRIVE_FOLDER_ID": getattr(
                settings, "GOOGLE_DRIVE_FOLDER_ID", ""
            ),
        }

        missing = [
            key for key, value in required_settings.items()
            if not value
        ]

        if missing:
            raise ValueError(
                f"Missing Google Drive settings: {', '.join(missing)}"
            )

        credentials = Credentials(
            token=None,
            refresh_token=required_settings["GOOGLE_DRIVE_REFRESH_TOKEN"],
            token_uri="https://oauth2.googleapis.com/token",
            client_id=required_settings["GOOGLE_DRIVE_CLIENT_ID"],
            client_secret=required_settings["GOOGLE_DRIVE_CLIENT_SECRET"],
            scopes=["https://www.googleapis.com/auth/drive.file"],
        )

        return build(
            "drive",
            "v3",
            credentials=credentials,
            cache_discovery=False,
        )

    def _is_drive_name(self, name):
        return name.startswith("gdrive/")

    def _get_file_id(self, name):
        if not self._is_drive_name(name):
            return None
        return name.split("/", 2)[1]

    def _save(self, name, content):

        if self._use_local_storage():
            return self.local_storage.save(name, content)

        try:

            service = self._service()
            original_name = os.path.basename(name)

            with tempfile.SpooledTemporaryFile(
                max_size=10 * 1024 * 1024,
                mode="w+b",
            ) as temp_file:

                for chunk in content.chunks():
                    temp_file.write(chunk)

                temp_file.seek(0)

                media = MediaIoBaseUpload(
                    temp_file,
                    mimetype=getattr(
                        content,
                        "content_type",
                        None,
                    ) or "application/octet-stream",
                    resumable=True,
                )

                result = service.files().create(
                    body={
                        "name": original_name,
                        "parents": [settings.GOOGLE_DRIVE_FOLDER_ID],
                    },
                    media_body=media,
                    fields="id",
                ).execute()

            safe_name = re.sub(
                r"[^a-zA-Z0-9._-]",
                "_",
                original_name,
            )

            return f"gdrive/{result['id']}/{safe_name}"

        except Exception:
            logger.exception("GOOGLE DRIVE FILE UPLOAD ERROR")
            raise

    def _open(self, name, mode="rb"):

        if not self._is_drive_name(name):
            return self.local_storage.open(name, mode)

        file_id = self._get_file_id(name)
        service = self._service()

        request = service.files().get_media(
            fileId=file_id
        )

        buffer = BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)

        done = False
        while not done:
            _, done = downloader.next_chunk()

        buffer.seek(0)
        return File(buffer)

    def exists(self, name):

        if not self._is_drive_name(name):
            return self.local_storage.exists(name)

        try:
            self._service().files().get(
                fileId=self._get_file_id(name),
                fields="id",
            ).execute()
            return True
        except Exception:
            return False

    def delete(self, name):

        if not self._is_drive_name(name):
            return self.local_storage.delete(name)

        self._service().files().delete(
            fileId=self._get_file_id(name)
        ).execute()

    def size(self, name):

        if not self._is_drive_name(name):
            return self.local_storage.size(name)

        result = self._service().files().get(
            fileId=self._get_file_id(name),
            fields="size",
        ).execute()

        return int(result.get("size", 0))

    def url(self, name):

        if not self._is_drive_name(name):
            return self.local_storage.url(name)

        file_id = self._get_file_id(name)
        return f"/drive-files/{file_id}/"

    def get_available_name(self, name, max_length=None):

        if self._use_local_storage():
            return self.local_storage.get_available_name(
                name,
                max_length=max_length,
            )

        return name