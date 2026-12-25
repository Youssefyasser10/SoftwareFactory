import csv
import io
import re
from pathlib import Path

from pypdf import PdfReader
from docx import Document
from openpyxl import load_workbook
from PIL import Image, UnidentifiedImageError


MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_EXTRACTED_CHARS = 30000

ALLOWED_EXTENSIONS = {
    ".pdf", ".docx", ".txt", ".csv", ".xlsx",
    ".png", ".jpg", ".jpeg", ".webp",
}

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


class FileReaderError(Exception):
    pass


def clean_text(value):
    value = str(value or "")
    value = re.sub(r"\x00", "", value)
    return value.strip()


def limit_text(text):
    text = clean_text(text)

    if len(text) > MAX_EXTRACTED_CHARS:
        return text[:MAX_EXTRACTED_CHARS] + "\n[تم اختصار المحتوى بسبب حد القراءة]"

    return text


def read_pdf(file_obj):
    reader = PdfReader(file_obj)

    if reader.is_encrypted:
        raise FileReaderError("ملفات PDF المحمية بكلمة مرور غير مدعومة.")

    pages = []

    for index, page in enumerate(reader.pages[:50]):
        content = page.extract_text() or ""

        if content.strip():
            pages.append(f"--- الصفحة {index + 1} ---\n{content}")

    return "\n\n".join(pages)


def read_docx(file_obj):
    document = Document(file_obj)

    paragraphs = [
        paragraph.text
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    return "\n".join(paragraphs)


def read_xlsx(file_obj):
    workbook = load_workbook(
        file_obj,
        read_only=True,
        data_only=True,
    )

    output = []

    try:
        for sheet in workbook.worksheets[:10]:
            output.append(f"--- ورقة: {sheet.title} ---")

            for row_index, row in enumerate(sheet.iter_rows(values_only=True)):
                if row_index >= 500:
                    output.append("[تم الوصول إلى حد الصفوف]")
                    break

                values = [
                    clean_text(value)
                    for value in row
                    if value is not None
                ]

                if values:
                    output.append(" | ".join(values))

                if sum(len(item) for item in output) >= MAX_EXTRACTED_CHARS:
                    break

            if sum(len(item) for item in output) >= MAX_EXTRACTED_CHARS:
                break
    finally:
        workbook.close()

    return "\n".join(output)


def read_txt(file_obj):
    raw = file_obj.read()

    for encoding in ("utf-8-sig", "utf-8", "cp1256", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue

    raise FileReaderError("تعذر قراءة ترميز الملف النصي.")


def read_csv(file_obj):
    raw = file_obj.read()

    decoded = None

    for encoding in ("utf-8-sig", "utf-8", "cp1256", "latin-1"):
        try:
            decoded = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue

    if decoded is None:
        raise FileReaderError("تعذر قراءة ملف CSV.")

    output = []

    for index, row in enumerate(csv.reader(io.StringIO(decoded))):
        if index >= 500:
            output.append("[تم الوصول إلى حد الصفوف]")
            break

        output.append(" | ".join(clean_text(cell) for cell in row))

        if sum(len(item) for item in output) >= MAX_EXTRACTED_CHARS:
            break

    return "\n".join(output)


def validate_image(file_obj):
    try:
        file_obj.seek(0)

        with Image.open(file_obj) as image:
            image.verify()

        file_obj.seek(0)

        with Image.open(file_obj) as image:
            if image.width > 8000 or image.height > 8000:
                raise FileReaderError("أبعاد الصورة كبيرة جدًا.")

            if image.width * image.height > 30_000_000:
                raise FileReaderError("دقة الصورة تتجاوز الحد المسموح.")

            return {
                "format": image.format,
                "width": image.width,
                "height": image.height,
                "mode": image.mode,
            }

    except (UnidentifiedImageError, OSError):
        raise FileReaderError("الصورة غير صالحة أو تنسيقها غير مدعوم.")


def extract_file_content(uploaded_file):
    filename = Path(uploaded_file.name).name
    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise FileReaderError("نوع الملف غير مدعوم.")

    if uploaded_file.size > MAX_FILE_SIZE:
        raise FileReaderError("الحد الأقصى لحجم الملف هو 10 ميجابايت.")

    uploaded_file.seek(0)

    if extension in IMAGE_EXTENSIONS:
        image_info = validate_image(uploaded_file)

        return {
            "kind": "image",
            "text": "",
            "image_info": image_info,
        }

    readers = {
        ".pdf": read_pdf,
        ".docx": read_docx,
        ".xlsx": read_xlsx,
        ".txt": read_txt,
        ".csv": read_csv,
    }

    try:
        extracted = readers[extension](uploaded_file)
    except FileReaderError:
        raise
    except Exception as exc:
        raise FileReaderError("تعذر استخراج محتوى الملف.") from exc

    return {
        "kind": "document",
        "text": limit_text(extracted),
        "image_info": None,
    }