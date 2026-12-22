
from decimal import Decimal

from django.core.management.base import BaseCommand
from products.models import ManagementProgram, ProgramFeature


FEATURES = [
    ("تقارير وإحصائيات متقدمة", "100.00"),
    ("نظام الإشعارات والتنبيهات", "100.00"),
    ("إدارة المستخدمين والصلاحيات", "100.00"),
    ("النسخ الاحتياطي واستعادة البيانات", "100.00"),
    ("مساعد الذكاء الاصطناعي", "200.00"),
    ("إدارة المدفوعات والفواتير", "100.00"),
    ("لوحة تحكم المدير Dashboard متقدمة", "80.00"),
    ("طباعة التقارير والفواتير PDF", "50.00"),
    ("استيراد وتصدير Excel", "50.00"),
    ("نظام صلاحيات متقدم", "50.00"),
    ("التنبيهات", "50.00"),
]


class Command(BaseCommand):
    help = "Add the approved features to all management programs"

    def handle(self, *args, **options):
        programs = ManagementProgram.objects.all()

        if not programs.exists():
            self.stdout.write(
                self.style.WARNING("No management programs found.")
            )
            return

        created_count = 0
        updated_count = 0

        for program in programs:
            for index, (name, price) in enumerate(FEATURES, start=1):
                feature, created = ProgramFeature.objects.update_or_create(
                    program=program,
                    name=name,
                    defaults={
                        "additional_price_egp": Decimal(price),
                        "is_active": True,
                        "is_optional": True,
                        "sort_order": index,
                    },
                )

                if created:
                    created_count += 1
                else:
                    updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Done! Programs: {programs.count()}, "
                f"Features created: {created_count}, "
                f"Features updated: {updated_count}"
            )
        )
