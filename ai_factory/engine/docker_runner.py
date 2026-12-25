import json
import subprocess
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
WORKSPACES_DIR = (BASE_DIR / "workspaces").resolve()

DOCKER_IMAGE = "python:3.13-slim"

MAX_FILES = 100
MAX_FILE_SIZE = 200_000
TIMEOUT_SECONDS = 30


STATIC_CHECK_SCRIPT = r"""
import ast
import json
from pathlib import Path

root = Path("/workspace")
checked = 0
errors = []

for path in root.rglob("*"):
    if path.is_symlink():
        errors.append("Symbolic links are not allowed.")
        continue

    if not path.is_file():
        continue

    checked += 1

    if checked > 100:
        errors.append("Too many files.")
        break

    try:
        if path.stat().st_size > 200000:
            errors.append(f"File too large: {path.name}")
            continue

        content = path.read_text(encoding="utf-8")

        if path.suffix == ".py":
            ast.parse(content, filename=str(path))

        elif path.suffix == ".json":
            json.loads(content)

    except Exception as exc:
        errors.append(f"{path.name}: {type(exc).__name__}")

result = {
    "passed": len(errors) == 0,
    "checked_files": checked,
    "errors": errors[:20],
    "message": "Static checks passed." if not errors else "Static checks failed."
}

print(json.dumps(result))
raise SystemExit(0 if not errors else 1)
"""


def validate_workspace(workspace):
    workspace = Path(workspace).resolve()
    root = WORKSPACES_DIR.resolve()

    if workspace == root or not workspace.is_relative_to(root):
        raise ValueError("مساحة المشروع خارج المسار المسموح.")

    if not workspace.is_dir():
        raise ValueError("مساحة المشروع غير موجودة.")

    files = list(workspace.rglob("*"))

    if len(files) > MAX_FILES * 3:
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

        command = [
            "docker", "run",
            "--rm",
            "--pull=never",
            "--network", "none",
            "--memory", "512m",
            "--cpus", "1",
            "--pids-limit", "64",
            "--read-only",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
            "--security-opt", "no-new-privileges",
            "--cap-drop", "ALL",
            "--user", "1000:1000",
            "--mount",
            f"type=bind,source={workspace},target=/workspace,readonly",
            "--workdir", "/workspace",
            DOCKER_IMAGE,
            "python", "-c", STATIC_CHECK_SCRIPT,
        ]

        result = subprocess.run(
            command,
            shell=False,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
            check=False,
        )

        stdout = result.stdout[:10000]
        stderr = result.stderr[:5000]

        try:
            details = json.loads(result.stdout)
        except (json.JSONDecodeError, TypeError):
            details = {}

        passed = (
            result.returncode == 0
            and details.get("passed") is True
        )

        return {
            "passed": passed,
            "returncode": result.returncode,
            "checked_files": details.get("checked_files", 0),
            "errors": details.get("errors", []),
            "message": details.get("message", ""),
            "stdout": stdout,
            "stderr": stderr,
        }

    except FileNotFoundError:
        return {
            "passed": False,
            "checked_files": 0,
            "errors": [],
            "error": "Docker غير مثبت أو غير متاح.",
        }

    except subprocess.TimeoutExpired:
        return {
            "passed": False,
            "checked_files": 0,
            "errors": [],
            "error": "انتهت مهلة الفحص.",
        }

    except Exception as exc:
        return {
            "passed": False,
            "checked_files": 0,
            "errors": [],
            "error": str(exc),
        }