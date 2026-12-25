import os
import json

from groq import Groq
from django.core.exceptions import ImproperlyConfigured


MODEL_NAME = "qwen/qwen3.8-27b"


def create_build_plan(project_plan):

    api_key = os.environ.get("GROQ_API_KEY")

    if not api_key:
        raise ImproperlyConfigured(
            "GROQ_API_KEY is not configured."
        )

    client = Groq(api_key=api_key)

    project_data = {
        "name": project_plan.project_name,
        "description": project_plan.description,
        "technologies": project_plan.technologies,
        "database": project_plan.database,
        "features": project_plan.features,
        "assumptions": project_plan.assumptions,
    }

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": """
أنت Software Architect محترف.

مهمتك إعداد خطة بناء تطبيق برمجي منظم.

أخرج JSON صالحًا فقط دون Markdown.

يجب أن يحتوي JSON على:

project_structure:
مصفوفة من الملفات والمجلدات.

implementation_steps:
مصفوفة خطوات التنفيذ بالترتيب.

modules:
مصفوفة الوحدات البرمجية.

testing_requirements:
مصفوفة متطلبات الاختبار.

security_requirements:
مصفوفة متطلبات الأمان.

لا تكتب كودًا تنفيذيًا في هذه المرحلة.
لا تطلب أسرارًا أو كلمات مرور.
لا تسمح بالوصول إلى ملفات النظام أو المشروع الأساسي.
لا تضف وظائف غير مطلوبة من العميل.
"""
            },
            {
                "role": "user",
                "content": json.dumps(
                    project_data,
                    ensure_ascii=False
                ),
            },
        ],
        response_format={"type": "json_object"},
        max_tokens=2500,
    )

    result = json.loads(
        response.choices[0].message.content
    )

    required_fields = [
        "project_structure",
        "implementation_steps",
        "modules",
        "testing_requirements",
        "security_requirements",
    ]

    for field in required_fields:
        if field not in result:
            raise ValueError(
                f"خطة البناء ناقصة: {field}"
            )

        if not isinstance(result[field], list):
            raise ValueError(
                f"صيغة {field} غير صحيحة."
            )

    return result