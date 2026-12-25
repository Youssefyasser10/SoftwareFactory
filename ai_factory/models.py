from django.db import models
from django.conf import settings


class AIProjectPlan(models.Model):

    STATUS_CHOICES = [
        ("pending", "بانتظار موافقة الإدارة"),
        ("approved", "تمت الموافقة"),
        ("rejected", "مرفوض"),
        ("planning", "جاري إعداد الخطة"),
        ("building", "جاري التنفيذ"),
        ("review", "بانتظار المراجعة النهائية"),
        ("completed", "مكتمل"),
        ("failed", "فشل التنفيذ"),
    ]

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_project_plans",
        verbose_name="العميل"
    )

    project_name = models.CharField(
        max_length=255,
        verbose_name="اسم المشروع"
    )

    original_request = models.TextField(
        verbose_name="طلب العميل"
    )

    description = models.TextField(
        blank=True,
        verbose_name="وصف المشروع"
    )

    technologies = models.JSONField(
        default=list,
        verbose_name="التقنيات"
    )

    database = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="قاعدة البيانات"
    )

    features = models.JSONField(
        default=list,
        verbose_name="المميزات"
    )
    assumptions = models.JSONField(
    default=list,
    blank=True,
    verbose_name="افتراضات الذكاء الاصطناعي"
)

    estimated_complexity = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="درجة التعقيد"
    )

    template_or_scratch = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="طريقة البناء"
    )

    estimated_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="التكلفة التقديرية"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
        verbose_name="الحالة"
    )

    admin_notes = models.TextField(
        blank=True,
        verbose_name="ملاحظات الإدارة"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخر تحديث"
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "خطة مشروع ذكاء اصطناعي"
        verbose_name_plural = "خطط مشاريع الذكاء الاصطناعي"

    def __str__(self):
        return self.project_name
class AIBuildLog(models.Model):

    STATUS_CHOICES = [
        ("started", "بدأ البناء"),
        ("generated", "تم إنشاء الملفات"),
        ("testing", "جاري الاختبار"),
        ("passed", "اجتاز الاختبارات"),
        ("failed", "فشل البناء أو الاختبار"),
    ]

    project = models.ForeignKey(
        AIProjectPlan,
        on_delete=models.CASCADE,
        related_name="build_logs",
        verbose_name="المشروع"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="started",
        verbose_name="حالة البناء"
    )

    generated_files = models.JSONField(
        default=list,
        blank=True,
        verbose_name="الملفات المنشأة"
    )

    test_results = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="نتائج الاختبارات"
    )

    build_plan = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="خطة البناء"
    )

    error_message = models.TextField(
        blank=True,
        verbose_name="رسالة الخطأ"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ البناء"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخر تحديث"
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "سجل بناء"
        verbose_name_plural = "سجلات البناء"

    def __str__(self):
        return f"Build #{self.id} - {self.project.project_name}"