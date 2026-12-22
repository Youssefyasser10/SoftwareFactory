
from django.conf import settings
from django.db import models
from orders.google_drive import GoogleDriveStorage

class Profile(models.Model):

    ROLE_CHOICES = [
        ('customer', 'عميل'),
        ('programmer', 'مبرمج'),
        ('manager', 'مدير'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='customer'
    )

    profile_image = models.ImageField(
    storage=GoogleDriveStorage(),
    upload_to='profiles/',
    blank=True,
    null=True
)

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"
