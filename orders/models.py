from decimal import Decimal, ROUND_HALF_UP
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
    demo_file = models.FileField(
    upload_to="orders/demos/",
    blank=True,
    null=True
)

    demo_url = models.URLField(blank=True)

    demo_notes = models.TextField(blank=True)
    def __str__(self):
        return f"Order #{self.id} - {self.program}"



class Payment(models.Model):

    PAYMENT_TYPE_CHOICES = [
        ("deposit", "عربون"),
        ("final", "دفعة نهائية"),
    ]

    PAYMENT_METHOD_CHOICES = [
        ("vodafone_cash", "Vodafone Cash"),
        ("orange_cash", "Orange Cash"),
    ]

    STATUS_CHOICES = [
        ("pending", "بانتظار المراجعة"),
        ("verified", "تم تأكيد الدفع"),
        ("rejected", "تم رفض الدفع"),
    ]

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="payments"
    )

    payment_type = models.CharField(
        max_length=20,
        choices=PAYMENT_TYPE_CHOICES
    )

    # المبلغ الأصلي بالدولار
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    # سعر الدولار وقت إنشاء الدفعة
    exchange_rate = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        default=Decimal("54.30")
    )

    # المبلغ المطلوب دفعه بالجنيه
    amount_egp = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00")
    )

    payment_method = models.CharField(
        max_length=30,
        choices=PAYMENT_METHOD_CHOICES
    )

    transaction_reference = models.CharField(
        max_length=100,
        blank=True
    )

    proof_image = models.ImageField(
        upload_to="payments/proofs/",
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )

    admin_notes = models.TextField(blank=True)

    verified_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self._state.adding and self.amount_egp == Decimal("0.00"):
            self.amount_egp = (
                self.amount * self.exchange_rate
            ).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP
            )

        super().save(*args, **kwargs)

    def __str__(self):
        return f"Payment #{self.id} - Order #{self.order_id}"



class FreeServiceRequest(models.Model):

    SERVICE_CHOICES = [
        ("landing_page", "صفحة هبوط"),
        ("registration_form", "نموذج تسجيل"),
        ("simple_system", "نظام بسيط"),
        ("consultation", "استشارة"),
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

    delivery_url = models.URLField(
        max_length=500,
        blank=True
    )

    delivery_file = models.FileField(
        upload_to="free_services/deliveries/",
        blank=True,
        null=True
    )

    delivery_notes = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="new"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Free Request #{self.id} - {self.service_type}"