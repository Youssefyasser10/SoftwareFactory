from django.db import models
from django.utils.text import slugify


class ProgramCategory(models.Model):
    name = models.CharField(
        max_length=150,
        verbose_name="اسم المجال"
    )

    slug = models.SlugField(
        max_length=180,
        unique=True,
        blank=True,
        verbose_name="الرابط المختصر"
    )

    description = models.TextField(
        blank=True,
        verbose_name="وصف المجال"
    )

    icon = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="الأيقونة"
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط"
    )

    sort_order = models.PositiveIntegerField(
        default=0,
        verbose_name="ترتيب العرض"
    )

    class Meta:
        verbose_name = "مجال"
        verbose_name_plural = "مجالات البرامج"
        ordering = ["sort_order", "name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class ManagementProgram(models.Model):
    category = models.ForeignKey(
        ProgramCategory,
        on_delete=models.PROTECT,
        related_name="programs",
        verbose_name="المجال"
    )

    name = models.CharField(
        max_length=180,
        verbose_name="اسم البرنامج"
    )

    slug = models.SlugField(
        max_length=200,
        blank=True,
        verbose_name="الرابط المختصر"
    )

    legacy_code = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True,
        verbose_name="كود البرنامج القديم"
    )

    description = models.TextField(
        blank=True,
        verbose_name="وصف البرنامج"
    )

    base_price_egp = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="السعر الأساسي بالجنيه"
    )

    image = models.ImageField(
        upload_to="products/",
        null=True,
        blank=True,
        verbose_name="صورة البرنامج"
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="متاح للعملاء"
    )

    is_featured = models.BooleanField(
        default=False,
        verbose_name="برنامج مميز"
    )

    sort_order = models.PositiveIntegerField(
        default=0,
        verbose_name="ترتيب العرض"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        verbose_name = "برنامج إداري"
        verbose_name_plural = "البرامج الإدارية"
        ordering = ["sort_order", "name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class ProgramFeature(models.Model):
    program = models.ForeignKey(
        ManagementProgram,
        on_delete=models.CASCADE,
        related_name="features",
        verbose_name="البرنامج"
    )

    name = models.CharField(
        max_length=180,
        verbose_name="اسم الخاصية"
    )

    description = models.TextField(
        blank=True,
        verbose_name="وصف الخاصية"
    )

    additional_price_egp = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="السعر الإضافي بالجنيه"
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="متاحة"
    )

    is_optional = models.BooleanField(
        default=True,
        verbose_name="اختيارية"
    )

    sort_order = models.PositiveIntegerField(
        default=0,
        verbose_name="ترتيب العرض"
    )

    class Meta:
        verbose_name = "خاصية برنامج"
        verbose_name_plural = "خصائص البرامج"
        ordering = ["sort_order", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["program", "name"],
                name="unique_program_feature_name"
            )
        ]

    def __str__(self):
        return f"{self.program.name} - {self.name}"