from django.core.management.base import BaseCommand

from apps.catalog import seeding

LABELS = {
    "countries": "کشورها",
    "migration_types": "انواع مهاجرت",
    "categories": "دسته‌ها",
    "fields_of_study": "رشته‌ها",
    "education_levels": "مقاطع تحصیلی",
}


class Command(BaseCommand):
    help = "داده‌های مرجع اولیه‌ی کاتالوگ را می‌سازد (idempotent و امن برای production)."

    def handle(self, *args, **options):
        created = seeding.seed_reference_data()
        for key, count in created.items():
            self.stdout.write(f"{LABELS[key]}: {count} مورد جدید")
        self.stdout.write(self.style.SUCCESS("داده‌های مرجع آماده است."))