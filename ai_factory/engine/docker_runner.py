import ast
import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
WORKSPACES_DIR = (BASE_DIR / "workspaces").resolve()

MAX_FILES = 100
MAX_FILE_SIZE = 200_000
MAX_FILES_LIMIT = MAX_FILES * 3


def validate_workspace(workspace):
    workspace = Path(workspace).resolve()
    root = WORKSPACES_DIR.resolve()

    if workspace == root or not workspace.is_relative_to(root):
        raise ValueError("مساحة المشروع خارج المسار المسموح.")

    if not workspace.is_dir():
        raise ValueError("مساحة المشروع غير موجودة.")

    files = list(workspace.rglob("*"))

    if len(files) > MAX_FILES_LIMIT:
        raise ValueError("عدد عناصر المشروع أكبر من الحد المسموح.")

    count = 0

    for path in files:

        if path.is_symlink():
            raise ValueError("الروابط الرمزية غير مسموحة.")

        resolved = path.resolve()

        if not resolved.is_relative_to(workspace):
            raise ValueError("تم اكتشاف مسار خارج مساحة المشروع.")

        if path.is_file():
            count += 1

            if count > MAX_FILES:
                raise ValueError("عدد الملفات أكبر من الحد المسموح.")

            if path.stat().st_size > MAX_FILE_SIZE:
                raise ValueError(
                    f"الملف أكبر من الحد المسموح: {path.name}"
                )

    return workspace


def run_static_checks(workspace):

    try:
        workspace = validate_workspace(workspace)

        checked = 0
        errors = []

        for path in workspace.rglob("*"):

            if path.is_symlink():
                errors.append("Symbolic links are not allowed.")
                continue

            if not path.is_file():
                continue

            checked += 1

            if checked > MAX_FILES:
                errors.append("Too many files.")
                break

            try:
                if path.stat().st_size > MAX_FILE_SIZE:
                    errors.append(
                        f"File too large: {path.name}"
                    )
                    continue

                suffix = path.suffix.lower()

                if suffix not in {".py", ".json"}:
                    continue

                content = path.read_text(encoding="utf-8")

                if suffix == ".py":
                    ast.parse(content, filename=str(path))

                elif suffix == ".json":
                    json.loads(content)

            except Exception as exc:
                errors.append(
                    f"{path.name}: {type(exc).__name__}"
                )

        passed = len(errors) == 0

        return {
            "passed": passed,
            "returncode": 0 if passed else 1,
            "checked_files": checked,
            "errors": errors[:20],
            "message": (
                "Static checks passed."
                if passed
                else "Static checks failed."
            ),
            "stdout": "",
            "stderr": "",
        }

    except Exception as exc:
        return {
            "passed": False,
            "returncode": 1,
            "checked_files": 0,
            "errors": [],
            "error": str(exc),
            "message": "Static checks failed.",
            "stdout": "",
            "stderr": "",
        }