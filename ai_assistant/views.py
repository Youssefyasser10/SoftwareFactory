from pathlib import Path

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.utils.html import strip_tags
from django.urls import reverse

from .models import Conversation, ChatMessage, ChatAttachment
from .services.chat import generate_reply
from .services.file_reader import (
    extract_file_content,
    FileReaderError,
)


MAX_FILES_PER_MESSAGE = 5
MAX_TOTAL_SIZE = 25 * 1024 * 1024
MAX_FILE_SIZE = 10 * 1024 * 1024


def chat_url(conversation):
    return (
        f"{reverse('ai_assistant:chat_home')}"
        f"?conversation={conversation.id}"
    )


@login_required
def chat_home(request):
    conversations = Conversation.objects.filter(
        user=request.user
    ).order_by("-updated_at")

    current_id = request.GET.get("conversation")

    if current_id:
        conversation = get_object_or_404(
            Conversation,
            id=current_id,
            user=request.user,
        )
    else:
        conversation = conversations.first()

    if not conversation:
        conversation = Conversation.objects.create(
            user=request.user,
            title="محادثة جديدة",
        )

    return render(
        request,
        "ai_assistant/chat.html",
        {
            "conversations": conversations,
            "conversation": conversation,
            "chat_messages": (
                conversation.messages
                .prefetch_related("attachments")
                .all()
            ),
        },
    )


@login_required
@require_POST
def new_conversation(request):
    conversation = Conversation.objects.create(
        user=request.user,
        title="محادثة جديدة",
    )

    return redirect(chat_url(conversation))


@login_required
@require_POST
def send_chat_message(request, conversation_id):
    conversation = get_object_or_404(
        Conversation,
        id=conversation_id,
        user=request.user,
    )

    content = strip_tags(
        request.POST.get("message", "")
    ).strip()

    uploaded_files = request.FILES.getlist("files")

    # التحقق من عدد الملفات
    if len(uploaded_files) > MAX_FILES_PER_MESSAGE:
        messages.error(
            request,
            f"الحد الأقصى {MAX_FILES_PER_MESSAGE} ملفات في الرسالة."
        )
        return redirect(chat_url(conversation))

    if not content and not uploaded_files:
        messages.error(
            request,
            "اكتب رسالة أو أرفق ملفًا."
        )
        return redirect(chat_url(conversation))

    # التحقق من حجم الملفات
    total_size = sum(file.size for file in uploaded_files)

    if total_size > MAX_TOTAL_SIZE:
        messages.error(
            request,
            "إجمالي حجم الملفات يجب ألا يتجاوز 25 ميجابايت."
        )
        return redirect(chat_url(conversation))

    for uploaded_file in uploaded_files:
        if uploaded_file.size > MAX_FILE_SIZE:
            messages.error(
                request,
                f"الملف {uploaded_file.name} أكبر من 10 ميجابايت."
            )
            return redirect(chat_url(conversation))

    if not content:
        content = (
            "من فضلك حلل الملفات المرفقة "
            "واشرح محتواها بالتفصيل."
        )

       # قراءة الملفات قبل حفظها
    import logging

    logger = logging.getLogger(__name__)

    prepared_files = []

    try:
        for uploaded_file in uploaded_files:
            logger.info(
                "Reading attachment: %s",
                uploaded_file.name
            )

            result = extract_file_content(uploaded_file)

            prepared_files.append({
                "file": uploaded_file,
                "result": result,
            })

    except FileReaderError as exc:
        logger.exception("File reader error")

        messages.error(request, str(exc))
        return redirect(chat_url(conversation))

    except Exception as exc:
        logger.exception("MOMKEN AI FILE READING ERROR")

        messages.error(
            request,
            f"فشل تحليل المرفقات: {type(exc).__name__}: {str(exc)[:300]}"
        )
        return redirect(chat_url(conversation))

    # إنشاء رسالة المستخدم أولاً
    user_message = ChatMessage.objects.create(
        conversation=conversation,
        role="user",
        content=content,
    )

    saved_attachments = []

    try:
        # حفظ كل ملف وربطه بالرسالة قبل استدعاء Groq
        for item in prepared_files:
            uploaded_file = item["file"]
            result = item["result"]

            attachment = ChatAttachment.objects.create(
                conversation=conversation,
                message=user_message,
                original_name=Path(
                    uploaded_file.name
                ).name[:255],
                file=uploaded_file,
                file_size=uploaded_file.size,
                file_type=Path(
                    uploaded_file.name
                ).suffix.lower(),
                extracted_text=result.get("text", ""),
            )

            saved_attachments.append(attachment)

    except Exception:
        user_message.delete()

        messages.error(
            request,
            "حدث خطأ أثناء حفظ المرفقات."
        )
        return redirect(chat_url(conversation))

    # تحديث عنوان المحادثة
    if conversation.messages.count() == 1:
        conversation.title = (
            content[:60] or "محادثة جديدة"
        )

    conversation.save(
        update_fields=["title", "updated_at"]
    )

    # الآن Groq يستطيع قراءة الرسالة ومرفقاتها
    try:
        reply = generate_reply(conversation)

        ChatMessage.objects.create(
            conversation=conversation,
            role="assistant",
            content=reply,
        )

        messages.success(
            request,
            "تم إرسال رسالتك وتحليل المرفقات."
        )

    except Exception:
        # نحتفظ برسالة المستخدم والملفات حتى لا تضيع
        messages.warning(
            request,
            "تم حفظ رسالتك والمرفقات، لكن تعذر الحصول على رد من المساعد. حاول مرة أخرى."
        )

    conversation.save(update_fields=["updated_at"])

    return redirect(chat_url(conversation))


@login_required
@require_POST
def delete_conversation(request, conversation_id):
    conversation = get_object_or_404(
        Conversation,
        id=conversation_id,
        user=request.user,
    )

    conversation.delete()

    messages.success(
        request,
        "تم حذف المحادثة."
    )

    return redirect("ai_assistant:chat_home")