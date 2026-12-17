"""تعریف «قدیمی‌بودن اطلاعات» (NF8). هم ادمین و هم بعداً API/گزارش‌ها از اینجا استفاده می‌کنند."""

import datetime

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from apps.common.models import PublishableModel

DEFAULT_STALE_AFTER_DAYS = 180


def stale_after() -> datetime.timedelta:
    """مهلت بررسی دوباره. با GUIDES_STALE_AFTER_DAYS در settings قابل تغییر است."""
    days = getattr(settings, "GUIDES_STALE_AFTER_DAYS", DEFAULT_STALE_AFTER_DAYS)
    return datetime.timedelta(days=days)


def _cutoff(now: datetime.datetime | None) -> datetime.datetime:
    return (now or timezone.now()) - stale_after()


def needs_review_q(*, now: datetime.datetime | None = None) -> Q:
    """راهنمای منتشرشده‌ای که هرگز بررسی نشده یا آخرین بررسی‌اش قدیمی است."""
    return Q(status=PublishableModel.Status.PUBLISHED) & (
        Q(last_verified_at__isnull=True) | Q(last_verified_at__lt=_cutoff(now))
    )


def up_to_date_q(*, now: datetime.datetime | None = None) -> Q:
    """راهنمای منتشرشده‌ای که در مهلت مجاز بررسی شده است."""
    return Q(
        status=PublishableModel.Status.PUBLISHED,
        last_verified_at__gte=_cutoff(now),
    )
