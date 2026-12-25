import re
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
WORKSPACES_DIR = (BASE_DIR / "workspaces").resolve()


def get_workspace(plan_id):
    workspace = (WORKSPACES_DIR / f"project_{plan_id}").resolve()

    if not workspace.is_relative_to(WORKSPACES_DIR):
        raise ValueError("مسار المشروع غير مسموح.")

    return workspace


def create_workspace(plan_id):
    if not isinstance(plan_id, int) or plan_id <= 0:
        raise ValueError("رقم المشروع غير صحيح.")

    workspace = get_workspace(plan_id)
    workspace.mkdir(parents=True, exist_ok=True)

    return workspace


def save_project_file(plan_id, relative_path, content):
    workspace = create_workspace(plan_id)

    relative_path = Path(relative_path)

    if relative_path.is_absolute():
        raise ValueError("المسارات المطلقة غير مسموحة.")

    if not relative_path.parts or ".." in relative_path.parts:
        raise ValueError("مسار الملف غير آمن.")

    if not re.fullmatch(r"[a-zA-Z0-9_./-]+", relative_path.as_posix()):
        raise ValueError("اسم الملف يحتوي على رموز غير مسموحة.")

    target = (workspace / relative_path).resolve()

    if not target.is_relative_to(workspace):
        raise ValueError("لا يمكن الكتابة خارج مساحة المشروع.")

    if not isinstance(content, str):
        raise ValueError("محتوى الملف يجب أن يكون نصًا.")

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")

    return target