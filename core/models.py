
import uuid
from django.db import models


class Visitor(models.Model):
    visitor_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    first_seen = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True)

    def __str__(self):
        return str(self.visitor_id)
class ContactMessage(models.Model):
    name = models.CharField(max_length=100, verbose_name="الاسم")
    email = models.EmailField(verbose_name="البريد الإلكتروني")
    subject = models.CharField(max_length=200, verbose_name="الموضوع")
    message = models.TextField(verbose_name="الرسالة")
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإرسال"
    )
    is_read = models.BooleanField(
        default=False,
        verbose_name="تمت القراءة"
    )

    def __str__(self):
        return f"{self.name} - {self.subject}"

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "رسالة تواصل"
        verbose_name_plural = "رسائل التواصل"
    user = models.ForeignKey(
    "auth.User",
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name="contact_messages"
)

    reply = models.TextField(
        blank=True,
        verbose_name="الرد"
    )

    replied_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاريخ الرد"
    )

    email_sent = models.BooleanField(
        default=False,
        verbose_name="تم إرسال البريد"
    )