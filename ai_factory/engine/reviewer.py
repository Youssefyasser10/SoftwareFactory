from pathlib import PurePosixPath


ALLOWED_EXTENSIONS = {
    ".py",
    ".html",
    ".css",
    ".js",
    ".json",
    ".md",
    ".txt",
    ".toml",
    ".yaml",
    ".yml",
    ".sql",
}

BLOCKED_NAMES = {
    ".env",
    "settings.py",
    "secrets.py",
    "credentials.json",
}

BLOCKED_PARTS = {
    ".git",
    "__pycache__",
    "venv",
    "node_modules",
}

MAX_FILES = 5
MAX_FILE_SIZE = 20000


def review_generated_files(files):

    if not isinstance(files, list) or not files:
        raise ValueError("لا توجد ملفات صالحة للمراجعة.")

    if len(files) > MAX_FILES:
        raise ValueError("عدد الملفات تجاوز الحد المسموح.")

    reviewed_paths = set()

    for item in files:

        if not isinstance(item, dict):
            raise ValueError("بيانات الملف غير صحيحة.")

        path = item.get("path")
        content = item.get("content")

        if not isinstance(path, str) or not isinstance(content, str):
            raise ValueError("مسار أو محتوى الملف غير صحيح.")

        file_path = PurePosixPath(path)

        if (
            file_path.is_absolute()
            or ".." in file_path.parts
            or "\\" in path
            or ":" in path
        ):
            raise ValueError("مسار الملف غير آمن.")

        if not file_path.parts:
            raise ValueError("اسم الملف غير صحيح.")

        if file_path.parts[0] != "app":
            raise ValueError("يجب أن تكون الملفات داخل app فقط.")

        if any(part.lower() in BLOCKED_PARTS for part in file_path.parts):
            raise ValueError("مسار الملف يحتوي على مجلد غير مسموح.")

        if file_path.name.lower() in BLOCKED_NAMES:
            raise ValueError("هذا الملف غير مسموح.")

        if file_path.suffix.lower() not in ALLOWED_EXTENSIONS:
            raise ValueError("امتداد الملف غير مسموح.")

        if path in reviewed_paths:
            raise ValueError("يوجد ملف مكرر.")

        if len(content.encode("utf-8")) > MAX_FILE_SIZE:
            raise ValueError("حجم الملف أكبر من الحد المسموح.")

        reviewed_paths.add(path)

    return True