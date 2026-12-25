import ast
import json
from pathlib import Path


def test_project_files(workspace):

    workspace = Path(workspace).resolve()

    if not workspace.exists() or not workspace.is_dir():
        raise ValueError("مساحة المشروع غير موجودة.")

    results = []

    for file_path in workspace.rglob("*"):

        if not file_path.is_file():
            continue

        resolved = file_path.resolve()

        if not resolved.is_relative_to(workspace):
            raise ValueError("تم اكتشاف ملف خارج مساحة المشروع.")

        relative_path = resolved.relative_to(workspace)

        try:
            content = resolved.read_text(encoding="utf-8")

            if not content.strip():
                results.append({
                    "file": str(relative_path),
                    "status": "failed",
                    "message": "الملف فارغ."
                })
                continue

            if resolved.suffix == ".py":
                ast.parse(content)

            elif resolved.suffix == ".json":
                json.loads(content)

            results.append({
                "file": str(relative_path),
                "status": "passed",
                "message": "اجتاز الفحص الأساسي."
            })

        except Exception as error:
            results.append({
                "file": str(relative_path),
                "status": "failed",
                "message": str(error)
            })

    return {
        "total": len(results),
        "passed": sum(
            1 for item in results
            if item["status"] == "passed"
        ),
        "failed": sum(
            1 for item in results
            if item["status"] == "failed"
        ),
        "results": results,
    }