from django.db.models import QuerySet
from django.utils import timezone


def set_active(*, queryset: QuerySet, is_active: bool) -> int:
    """فعال/غیرفعال کردن گروهی. تعداد رکوردهای تغییرکرده را برمی‌گرداند.

    تنها نقطه نوشتن برای وضعیت فعال بودن است؛ در تسک ۲۴ invalidate کش اینجا اضافه می‌شود.
    """
    return queryset.update(is_active=is_active, updated_at=timezone.now())