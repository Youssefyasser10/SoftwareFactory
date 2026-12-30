from django.conf import settings
from django.db import models


class SmartModule(models.Model):

    COLOR_CHOICES = [
        ("blue", "أزرق"),
        ("purple", "بنفسجي"),
        ("green", "أخضر"),
        ("orange", "برتقالي"),
        ("cyan", "سماوي"),
        ("red", "أحمر"),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="smartops_modules",
        verbose_name="المالك",
    )

    name = models.CharField(max_length=150, verbose_name="اسم الوحدة")
    description = models.TextField(blank=True, verbose_name="وصف الوحدة")
    icon = models.CharField(max_length=50, default="grid", verbose_name="الأيقونة")

    color = models.CharField(
        max_length=20,
        choices=COLOR_CHOICES,
        default="blue",
        verbose_name="اللون",
    )

    is_active = models.BooleanField(default=True, verbose_name="نشطة")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ الإنشاء")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="آخر تحديث")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "وحدة نظام"
        verbose_name_plural = "وحدات النظام"

    def __str__(self):
        return self.name


class SmartTable(models.Model):
    """
    جدول مخصص ينشئه المستخدم داخل إحدى وحداته.
    """

    module = models.ForeignKey(
        SmartModule,
        on_delete=models.CASCADE,
        related_name="tables",
        verbose_name="الوحدة",
    )

    name = models.CharField(
        max_length=150,
        verbose_name="اسم الجدول",
    )

    description = models.TextField(
        blank=True,
        verbose_name="وصف الجدول",
    )

    icon = models.CharField(
        max_length=50,
        default="table",
        verbose_name="الأيقونة",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["module", "name"],
                name="unique_smart_table_name_per_module",
            )
        ]
        verbose_name = "جدول مخصص"
        verbose_name_plural = "الجداول المخصصة"

    def __str__(self):
        return self.name


class SmartField(models.Model):
    """
    تعريف حقل داخل جدول مخصص.
    """

    FIELD_TYPES = [
        ("text", "نص قصير"),
        ("long_text", "نص طويل"),
        ("integer", "رقم صحيح"),
        ("decimal", "رقم عشري"),
        ("date", "تاريخ"),
        ("boolean", "نعم / لا"),
        ("choice", "قائمة اختيارات"),
        ("email", "بريد إلكتروني"),
    ]

    table = models.ForeignKey(
        SmartTable,
        on_delete=models.CASCADE,
        related_name="fields",
        verbose_name="الجدول",
    )

    name = models.CharField(
        max_length=100,
        verbose_name="اسم الحقل",
    )

    key = models.SlugField(
        max_length=100,
        verbose_name="المفتاح البرمجي",
        help_text="معرّف إنجليزي فريد للحقل، مثل customer_name",
    )

    field_type = models.CharField(
        max_length=20,
        choices=FIELD_TYPES,
        default="text",
        verbose_name="نوع الحقل",
    )

    is_required = models.BooleanField(
        default=False,
        verbose_name="حقل مطلوب",
    )

    default_value = models.CharField(
        max_length=500,
        blank=True,
        verbose_name="القيمة الافتراضية",
    )

    choices = models.JSONField(
        default=list,
        blank=True,
        verbose_name="الاختيارات",
        help_text="تستخدم مع نوع قائمة الاختيارات.",
    )

    position = models.PositiveIntegerField(
        default=0,
        verbose_name="الترتيب",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["position", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["table", "key"],
                name="unique_smart_field_key_per_table",
            )
        ]
        verbose_name = "حقل مخصص"
        verbose_name_plural = "الحقول المخصصة"

    def __str__(self):
        return f"{self.name} ({self.table.name})"


class SmartRecord(models.Model):
    """
    سجل بيانات داخل جدول مخصص.
    تُحفظ القيم وفق مفاتيح الحقول في JSONField.
    """

    table = models.ForeignKey(
        SmartTable,
        on_delete=models.CASCADE,
        related_name="records",
        verbose_name="الجدول",
    )

    data = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="بيانات السجل",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "سجل بيانات"
        verbose_name_plural = "سجلات البيانات"

    def __str__(self):
        return f"سجل #{self.pk} - {self.table.name}"
# =====================================================
# SmartOps Automations
# =====================================================

class SmartAutomation(models.Model):

    TRIGGER_CHOICES = [
        ("record_created", "عند إضافة سجل"),
        ("record_updated", "عند تعديل سجل"),
        ("record_deleted", "عند حذف سجل"),
    ]

    ACTION_CHOICES = [
        ("log_event", "تسجيل حدث"),
        ("activate_module", "تفعيل الوحدة"),
        ("deactivate_module", "إيقاف الوحدة"),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="smartops_automations",
        verbose_name="المالك",
    )

    module = models.ForeignKey(
        SmartModule,
        on_delete=models.CASCADE,
        related_name="automations",
        verbose_name="الوحدة",
    )

    table = models.ForeignKey(
        SmartTable,
        on_delete=models.CASCADE,
        related_name="automations",
        verbose_name="الجدول",
    )

    name = models.CharField(
        max_length=150,
        verbose_name="اسم القاعدة",
    )

    description = models.TextField(
        blank=True,
        verbose_name="وصف القاعدة",
    )

    trigger = models.CharField(
        max_length=30,
        choices=TRIGGER_CHOICES,
        verbose_name="حدث التشغيل",
    )

    action = models.CharField(
        max_length=30,
        choices=ACTION_CHOICES,
        default="log_event",
        verbose_name="الإجراء",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="مفعلة",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخر تحديث",
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "عملية تلقائية"
        verbose_name_plural = "العمليات التلقائية"

    def __str__(self):
        return self.name


class SmartAutomationLog(models.Model):

    STATUS_CHOICES = [
        ("success", "نجاح"),
        ("failed", "فشل"),
    ]

    automation = models.ForeignKey(
        SmartAutomation,
        on_delete=models.CASCADE,
        related_name="logs",
        verbose_name="القاعدة",
    )

    record_id = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="رقم السجل",
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="success",
        verbose_name="حالة التنفيذ",
    )

    message = models.TextField(
        blank=True,
        verbose_name="تفاصيل التنفيذ",
    )

    executed_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="وقت التنفيذ",
    )

    class Meta:
        ordering = ["-executed_at"]
        verbose_name = "سجل تنفيذ تلقائي"
        verbose_name_plural = "سجلات التنفيذ"

    def __str__(self):
        return f"{self.automation.name} - {self.get_status_display()}"
# =====================================================
# SmartOps Custom Dashboard Builder
# =====================================================

class SmartDashboard(models.Model):

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="smartops_dashboards",
        verbose_name="المالك",
    )

    name = models.CharField(
        max_length=150,
        verbose_name="اسم لوحة التحكم",
    )

    description = models.TextField(
        blank=True,
        verbose_name="وصف لوحة التحكم",
    )

    icon = models.CharField(
        max_length=50,
        default="layout-dashboard",
        verbose_name="الأيقونة",
    )

    is_default = models.BooleanField(
        default=False,
        verbose_name="لوحة التحكم الافتراضية",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="نشطة",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخر تحديث",
    )

    class Meta:
        ordering = ["-is_default", "-updated_at"]
        verbose_name = "لوحة تحكم مخصصة"
        verbose_name_plural = "لوحات التحكم المخصصة"

    def __str__(self):
        return self.name


class SmartDashboardWidget(models.Model):

    WIDGET_TYPES = [
        ("number", "رقم وإحصائية"),
        ("records", "عدد السجلات"),
        ("table", "جدول بيانات"),
        ("bar_chart", "رسم بياني بالأعمدة"),
        ("line_chart", "رسم بياني خطي"),
        ("pie_chart", "رسم بياني دائري"),
    ]

    AGGREGATION_CHOICES = [
        ("count", "عدد السجلات"),
        ("sum", "المجموع"),
        ("average", "المتوسط"),
        ("maximum", "أكبر قيمة"),
        ("minimum", "أصغر قيمة"),
    ]

    dashboard = models.ForeignKey(
        SmartDashboard,
        on_delete=models.CASCADE,
        related_name="widgets",
        verbose_name="لوحة التحكم",
    )

    table = models.ForeignKey(
        SmartTable,
        on_delete=models.CASCADE,
        related_name="dashboard_widgets",
        verbose_name="جدول البيانات",
    )

    title = models.CharField(
        max_length=150,
        verbose_name="عنوان العنصر",
    )

    widget_type = models.CharField(
        max_length=30,
        choices=WIDGET_TYPES,
        default="number",
        verbose_name="نوع العنصر",
    )

    aggregation = models.CharField(
        max_length=20,
        choices=AGGREGATION_CHOICES,
        default="count",
        verbose_name="طريقة الحساب",
    )

    field = models.ForeignKey(
        SmartField,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="dashboard_widgets",
        verbose_name="حقل الحساب",
    )

    position = models.PositiveIntegerField(
        default=0,
        verbose_name="الترتيب",
    )

    width = models.PositiveSmallIntegerField(
        default=6,
        verbose_name="عرض العنصر",
        help_text="من 1 إلى 12",
    )

    settings = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="إعدادات العرض",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["position", "id"]
        verbose_name = "عنصر لوحة تحكم"
        verbose_name_plural = "عناصر لوحة التحكم"

    def __str__(self):
        return self.title


class SmartDashboardLayout(models.Model):

    dashboard = models.OneToOneField(
        SmartDashboard,
        on_delete=models.CASCADE,
        related_name="layout",
        verbose_name="لوحة التحكم",
    )

    columns = models.PositiveSmallIntegerField(
        default=12,
        verbose_name="عدد الأعمدة",
    )

    gap = models.PositiveSmallIntegerField(
        default=16,
        verbose_name="المسافة بين العناصر",
    )

    configuration = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="إعدادات التخطيط",
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "تنسيق لوحة التحكم"
        verbose_name_plural = "تنسيقات لوحات التحكم"

    def __str__(self):
        return f"تنسيق: {self.dashboard.name}"
# =====================================================
# SmartOps Custom Reports Builder
# =====================================================

class SmartReport(models.Model):

    REPORT_TYPES = [
        ("table", "تقرير جدولي"),
        ("summary", "تقرير ملخص"),
        ("grouped", "تقرير مجمع"),
        ("chart", "تقرير بياني"),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="smartops_reports",
        verbose_name="المالك",
    )

    module = models.ForeignKey(
        SmartModule,
        on_delete=models.CASCADE,
        related_name="reports",
        verbose_name="الوحدة",
    )

    table = models.ForeignKey(
        SmartTable,
        on_delete=models.CASCADE,
        related_name="reports",
        verbose_name="جدول البيانات",
    )

    name = models.CharField(
        max_length=150,
        verbose_name="اسم التقرير",
    )

    description = models.TextField(
        blank=True,
        verbose_name="وصف التقرير",
    )

    report_type = models.CharField(
        max_length=20,
        choices=REPORT_TYPES,
        default="table",
        verbose_name="نوع التقرير",
    )

    selected_fields = models.JSONField(
        default=list,
        blank=True,
        verbose_name="الحقول المختارة",
    )

    filters = models.JSONField(
        default=list,
        blank=True,
        verbose_name="شروط التصفية",
    )

    group_by = models.ForeignKey(
        SmartField,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="grouped_reports",
        verbose_name="التجميع حسب",
    )

    sort_field = models.ForeignKey(
        SmartField,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sorted_reports",
        verbose_name="الترتيب حسب",
    )

    sort_direction = models.CharField(
        max_length=4,
        choices=[
            ("asc", "تصاعدي"),
            ("desc", "تنازلي"),
        ],
        default="desc",
        verbose_name="اتجاه الترتيب",
    )

    chart_type = models.CharField(
        max_length=20,
        choices=[
            ("bar", "أعمدة"),
            ("line", "خطي"),
            ("pie", "دائري"),
        ],
        default="bar",
        verbose_name="نوع الرسم البياني",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخر تحديث",
    )

    class Meta:
        ordering = ["-updated_at"]
        verbose_name = "تقرير مخصص"
        verbose_name_plural = "التقارير المخصصة"

    def __str__(self):
        return self.name


class SmartReportLog(models.Model):

    STATUS_CHOICES = [
        ("success", "نجاح"),
        ("failed", "فشل"),
    ]

    report = models.ForeignKey(
        SmartReport,
        on_delete=models.CASCADE,
        related_name="logs",
        verbose_name="التقرير",
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="success",
        verbose_name="حالة التنفيذ",
    )

    records_count = models.PositiveIntegerField(
        default=0,
        verbose_name="عدد السجلات",
    )

    message = models.TextField(
        blank=True,
        verbose_name="تفاصيل التنفيذ",
    )

    executed_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="وقت التنفيذ",
    )

    class Meta:
        ordering = ["-executed_at"]
        verbose_name = "سجل تشغيل تقرير"
        verbose_name_plural = "سجلات تشغيل التقارير"

    def __str__(self):
        return f"{self.report.name} - {self.get_status_display()}"
# =====================================================
# SmartOps Users & Permissions
# =====================================================

class SmartModuleMember(models.Model):

    ROLE_CHOICES = [
        ("admin", "مدير الوحدة"),
        ("editor", "محرر"),
        ("viewer", "مشاهد"),
        ("custom", "صلاحيات مخصصة"),
    ]

    module = models.ForeignKey(
        SmartModule,
        on_delete=models.CASCADE,
        related_name="members",
        verbose_name="الوحدة",
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="smartops_memberships",
        verbose_name="المستخدم",
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default="viewer",
        verbose_name="الدور",
    )

    can_view = models.BooleanField(
        default=True,
        verbose_name="عرض البيانات",
    )

    can_create = models.BooleanField(
        default=False,
        verbose_name="إضافة سجلات",
    )

    can_edit = models.BooleanField(
        default=False,
        verbose_name="تعديل السجلات",
    )

    can_delete = models.BooleanField(
        default=False,
        verbose_name="حذف السجلات",
    )

    can_manage_tables = models.BooleanField(
        default=False,
        verbose_name="إدارة الجداول والحقول",
    )

    can_manage_automations = models.BooleanField(
        default=False,
        verbose_name="إدارة العمليات التلقائية",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="عضوية نشطة",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإضافة",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخر تحديث",
    )

    class Meta:
        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["module", "user"],
                name="unique_smartops_module_member",
            )
        ]

        verbose_name = "عضو وحدة"
        verbose_name_plural = "أعضاء الوحدات"

    def __str__(self):
        return f"{self.user} - {self.module.name}"

    def apply_role_permissions(self):

        if self.role == "admin":
            self.can_view = True
            self.can_create = True
            self.can_edit = True
            self.can_delete = True
            self.can_manage_tables = True
            self.can_manage_automations = True

        elif self.role == "editor":
            self.can_view = True
            self.can_create = True
            self.can_edit = True
            self.can_delete = False
            self.can_manage_tables = False
            self.can_manage_automations = False

        elif self.role == "viewer":
            self.can_view = True
            self.can_create = False
            self.can_edit = False
            self.can_delete = False
            self.can_manage_tables = False
            self.can_manage_automations = False

    def save(self, *args, **kwargs):
        self.apply_role_permissions()
        super().save(*args, **kwargs)
class SmartWorkspaceSettings(models.Model):

    CURRENCY_CHOICES = [
        ("EGP", "الجنيه المصري"),
        ("USD", "الدولار الأمريكي"),
        ("SAR", "الريال السعودي"),
        ("AED", "الدرهم الإماراتي"),
    ]

    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="smartops_settings",
        verbose_name="مالك مساحة العمل",
    )

    workspace_name = models.CharField(
        max_length=150,
        default="مساحة العمل الخاصة بي",
        verbose_name="اسم مساحة العمل",
    )

    description = models.TextField(
        blank=True,
        verbose_name="وصف مساحة العمل",
    )

    currency = models.CharField(
        max_length=10,
        choices=CURRENCY_CHOICES,
        default="EGP",
        verbose_name="العملة",
    )

    timezone = models.CharField(
        max_length=100,
        default="Africa/Cairo",
        verbose_name="المنطقة الزمنية",
    )

    show_statistics = models.BooleanField(
        default=True,
        verbose_name="عرض الإحصائيات",
    )

    email_notifications = models.BooleanField(
        default=True,
        verbose_name="إشعارات البريد الإلكتروني",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "إعدادات مساحة العمل"
        verbose_name_plural = "إعدادات مساحات العمل"

    def __str__(self):
        return f"إعدادات {self.owner}"