import re
import bleach
import markdown

from django import template
from django.utils.safestring import mark_safe

register = template.Library()


ALLOWED_TAGS = [
    "p", "br",
    "strong", "b", "em", "i", "del",
    "h1", "h2", "h3", "h4",
    "blockquote",
    "ul", "ol", "li",
    "pre", "code",
    "hr",
    "table", "thead", "tbody", "tr", "th", "td",
    "a",
]

ALLOWED_ATTRIBUTES = {
    "a": ["href", "title", "rel"],
    "code": ["class"],
    "pre": ["class"],
}

ALLOWED_PROTOCOLS = ["http", "https", "mailto"]


@register.filter(name="ai_markdown")
def ai_markdown(value):
    if not value:
        return ""

    source = str(value).strip()

    # إصلاح المسافات الزائدة بين أسطر Markdown
    source = source.replace("\r\n", "\n").replace("\r", "\n")

    # ضمان وجود مسافة بين عناوين Markdown ومحتواها
    source = re.sub(r"(?m)^(#{1,6})(\S)", r"\1 \2", source)

    # تحويل Markdown إلى HTML
    rendered = markdown.markdown(
        source,
        extensions=[
            "fenced_code",
            "tables",
            "nl2br",
            "sane_lists",
            "attr_list",
        ],
        output_format="html5",
    )

    # تنظيف HTML لمنع إدخال عناصر أو خصائص خطرة
    cleaned = bleach.clean(
        rendered,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        protocols=ALLOWED_PROTOCOLS,
        strip=True,
    )

    return mark_safe(cleaned)