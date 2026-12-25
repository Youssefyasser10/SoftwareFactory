import os
import json

from groq import Groq
from django.core.exceptions import ImproperlyConfigured
from django.db import transaction

from .models import AIProjectPlan


MODEL_NAME = "qwen/qwen3.8-27b"


def analyze_project_request(request_text):
    api_key = os.environ.get("GROQ_API_KEY")

    if not api_key:
        raise ImproperlyConfigured(
            "GROQ_API_KEY is not configured."
        )

    client = Groq(api_key=api_key)

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": (
                    "أنت مهندس تحليل أنظمة محترف. "
                    "حلل طلب العميل وأخرج JSON صالحًا فقط دون Markdown. "
                    "لا تفترض تفاصيل غير مذكورة؛ وضّح الافتراضات."
                ),
            },
            {
                "role": "user",
                "content": f"""
حلل طلب إنشاء البرنامج التالي:

{request_text}

أخرج JSON يحتوي على:
project_name
description
technologies (array)
database
features (array)
estimated_complexity
template_or_scratch
assumptions (array)
""",
            },
        ],
        response_format={"type": "json_object"},
        max_tokens=1200,
    )

    content = response.choices[0].message.content
    result = json.loads(content)

    return result


@transaction.atomic
def create_project_plan(customer, request_text):

    if not request_text or not request_text.strip():
        raise ValueError("طلب المشروع لا يمكن أن يكون فارغًا.")

    result = analyze_project_request(request_text)

    required_fields = [
        "project_name",
        "description",
        "technologies",
        "database",
        "features",
        "estimated_complexity",
        "template_or_scratch",
    ]

    for field in required_fields:
        if field not in result:
            raise ValueError(
                f"الذكاء الاصطناعي لم يُرجع الحقل: {field}"
            )

    if not isinstance(result["technologies"], list):
        raise ValueError("صيغة التقنيات غير صحيحة.")

    if not isinstance(result["features"], list):
        raise ValueError("صيغة الخصائص غير صحيحة.")

    if not isinstance(result.get("assumptions", []), list):
        raise ValueError("صيغة الافتراضات غير صحيحة.")

    plan = AIProjectPlan.objects.create(
        customer=customer,
        project_name=result["project_name"],
        original_request=request_text,
        description=result["description"],
        technologies=result["technologies"],
        database=result["database"],
        features=result["features"],
        assumptions=result.get("assumptions", []),
        estimated_complexity=result["estimated_complexity"],
        template_or_scratch=result["template_or_scratch"],
        status="pending",
    )

    return plan, result