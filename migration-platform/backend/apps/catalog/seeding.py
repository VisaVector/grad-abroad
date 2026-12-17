"""داده‌های مرجع اولیه‌ی کاتالوگ (کشور، نوع مهاجرت، دسته، رشته، مقطع).

قواعد:
- idempotent است: اجرای چندباره چیزی را تکثیر نمی‌کند.
- فقط رکوردهای موجودنبوده ساخته می‌شوند؛ تغییرات ادمین (نام، فعال/غیرفعال)
  هرگز بازنویسی نمی‌شود.
"""

from django.db import transaction
from django.db.models import Model

from .models import Category, Country, EducationLevel, FieldOfStudy, MigrationType

# (slug, iso_code, name, name_en)
COUNTRIES: tuple[tuple[str, str, str, str], ...] = (
    ("germany", "DE", "آلمان", "Germany"),
    ("canada", "CA", "کانادا", "Canada"),
    ("australia", "AU", "استرالیا", "Australia"),
    ("netherlands", "NL", "هلند", "Netherlands"),
    ("sweden", "SE", "سوئد", "Sweden"),
    ("italy", "IT", "ایتالیا", "Italy"),
    ("france", "FR", "فرانسه", "France"),
    ("united-kingdom", "GB", "بریتانیا", "United Kingdom"),
    ("united-states", "US", "آمریکا", "United States"),
    ("turkey", "TR", "ترکیه", "Turkey"),
    ("malaysia", "MY", "مالزی", "Malaysia"),
    ("austria", "AT", "اتریش", "Austria"),
    ("finland", "FI", "فنلاند", "Finland"),
    ("hungary", "HU", "مجارستان", "Hungary"),
)

# (slug, name)
MIGRATION_TYPES: tuple[tuple[str, str], ...] = (
    ("study", "تحصیلی"),
    ("work", "کاری"),
    ("skilled-migration", "مهاجرت مهارتی"),
    ("family-reunion", "پیوند خانوادگی"),
)

CATEGORIES: tuple[tuple[str, str], ...] = (
    ("admission", "پذیرش"),
    ("visa", "ویزا"),
    ("scholarship", "بورسیه و کمک‌هزینه"),
    ("language-exams", "آزمون‌های زبان"),
    ("living-costs", "هزینه‌های زندگی"),
    ("residence", "اقامت"),
    ("documents", "مدارک و ترجمه"),
)

FIELDS_OF_STUDY: tuple[tuple[str, str], ...] = (
    ("computer-engineering", "مهندسی کامپیوتر"),
    ("electrical-engineering", "مهندسی برق"),
    ("mechanical-engineering", "مهندسی مکانیک"),
    ("civil-engineering", "مهندسی عمران"),
    ("medicine", "پزشکی"),
    ("management", "مدیریت و اقتصاد"),
    ("humanities", "علوم انسانی"),
    ("basic-sciences", "علوم پایه"),
)

EDUCATION_LEVELS: tuple[tuple[str, str], ...] = (
    ("bachelor", "کارشناسی"),
    ("master", "کارشناسی ارشد"),
    ("phd", "دکتری"),
    ("postdoc", "پسادکتری"),
)

_SIMPLE_SETS: tuple[tuple[str, type[Model], tuple[tuple[str, str], ...]], ...] = (
    ("migration_types", MigrationType, MIGRATION_TYPES),
    ("categories", Category, CATEGORIES),
    ("fields_of_study", FieldOfStudy, FIELDS_OF_STUDY),
    ("education_levels", EducationLevel, EDUCATION_LEVELS),
)


def _seed_simple(model: type[Model], rows: tuple[tuple[str, str], ...]) -> int:
    created = 0
    for position, (slug, name) in enumerate(rows, start=1):
        _, was_created = model.objects.get_or_create(
            slug=slug,
            defaults={"name": name, "sort_order": position * 10},
        )
        created += int(was_created)
    return created


def _seed_countries() -> int:
    created = 0
    for position, (slug, iso_code, name, name_en) in enumerate(COUNTRIES, start=1):
        _, was_created = Country.objects.get_or_create(
            slug=slug,
            defaults={
                "iso_code": iso_code,
                "name": name,
                "name_en": name_en,
                "sort_order": position * 10,
            },
        )
        created += int(was_created)
    return created


@transaction.atomic
def seed_reference_data() -> dict[str, int]:
    """داده‌های مرجع را می‌سازد و تعداد رکوردهای تازه‌ساخته را برمی‌گرداند."""
    created = {"countries": _seed_countries()}
    for key, model, rows in _SIMPLE_SETS:
        created[key] = _seed_simple(model, rows)
    return created