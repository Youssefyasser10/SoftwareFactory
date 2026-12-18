
from django.db import models


class Order(models.Model):

    STATUS_CHOICES = [
        ("pending", "قيد المراجعة"),
        ("awaiting_payment", "بانتظار الدفع"),
        ("paid", "تم الدفع"),
        ("in_progress", "جاري التنفيذ"),
        ("completed", "مكتمل"),
        ("cancelled", "ملغي"),
    ]

    PAYMENT_CHOICES = [
        ("vodafone_cash", "Vodafone Cash"),
        ("orange_cash", "Orange Cash"),
    ]

    customer = models.ForeignKey(
        "auth.User",
        on_delete=models.CASCADE,
        related_name="orders"
    )

    program = models.CharField(max_length=100)
    build_type = models.CharField(max_length=50)
    platform = models.CharField(max_length=50)
    language = models.CharField(max_length=50)
    modules = models.JSONField(default=list, blank=True)
    primary_color = models.CharField(
    max_length=7,
    default="#2563EB"
    )
    secondary_color = models.CharField(
        max_length=7,
        default="#0D9488"
    )
    features = models.JSONField(default=list)

    total_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    estimated_days = models.PositiveIntegerField(default=0)

    payment_method = models.CharField(
        max_length=30,
        choices=PAYMENT_CHOICES,
        blank=True
    )

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="pending"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order #{self.id} - {self.program}"
class FreeServiceRequest(models.Model):

    SERVICE_CHOICES = [
        ("landing_page", "صفحة تعريفية"),
        ("registration_form", "نموذج تسجيل أو طلب"),
        ("simple_system", "برنامج إداري بسيط"),
        ("consultation", "استشارة تقنية"),
    ]

    STATUS_CHOICES = [
        ("new", "طلب جديد"),
        ("reviewing", "قيد المراجعة"),
        ("accepted", "تم القبول"),
        ("completed", "مكتمل"),
        ("rejected", "مرفوض"),
    ]

    customer = models.ForeignKey(
        "auth.User",
        on_delete=models.CASCADE,
        related_name="free_service_requests"
    )

    service_type = models.CharField(
        max_length=50,
        choices=SERVICE_CHOICES
    )

    description = models.TextField()
        # بيانات تسليم الخدمة للعميل
    delivery_url = models.URLField(
        max_length=500,
        blank=True
    )

    delivery_file = models.FileField(
        upload_to="free_services/deliveries/",
        blank=True,
        null=True
    )

    delivery_notes = models.TextField(
        blank=True
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="new"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Free Request #{self.id}"