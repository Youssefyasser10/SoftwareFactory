
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("orders", "0009_alter_freeservicerequest_delivery_file_and_more"),
    ]

    operations = [
        # الطلبات القديمة تُسجل بالدولار
        migrations.AddField(
            model_name="order",
            name="currency",
            field=models.CharField(
                choices=[
                    ("USD", "دولار أمريكي"),
                    ("EGP", "جنيه مصري"),
                ],
                default="USD",
                max_length=3,
            ),
        ),

        # المدفوعات القديمة تُسجل بالدولار
        migrations.AddField(
            model_name="payment",
            name="currency",
            field=models.CharField(
                choices=[
                    ("USD", "دولار أمريكي"),
                    ("EGP", "جنيه مصري"),
                ],
                default="USD",
                max_length=3,
            ),
        ),

        # العملة الافتراضية للطلبات الجديدة هي الجنيه
        migrations.AlterField(
            model_name="order",
            name="currency",
            field=models.CharField(
                choices=[
                    ("USD", "دولار أمريكي"),
                    ("EGP", "جنيه مصري"),
                ],
                default="EGP",
                max_length=3,
            ),
        ),

        # العملة الافتراضية للدفعات الجديدة هي الجنيه
        migrations.AlterField(
            model_name="payment",
            name="currency",
            field=models.CharField(
                choices=[
                    ("USD", "دولار أمريكي"),
                    ("EGP", "جنيه مصري"),
                ],
                default="EGP",
                max_length=3,
            ),
        ),
    ]
