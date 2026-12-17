"""تنها نقطه نوشتن (قوانین کسب‌وکار) برای اپ guides.

همه توابع keyword-only‌اند و در یک transaction اجرا می‌شوند. قبل از تغییر، ردیف راهنما
قفل می‌شود (select_for_update) تا دو درخواست هم‌زمان وضعیت را خراب نکنند.
"""

import datetime
from collections.abc import Iterable

from django.db import transaction
from django.utils import timezone

from apps.common.exceptions import DomainError
from apps.guides.models import Guide, GuideStep, Source


# ----------------------------------------------------------------- خطاها
class GuideHasNoSource(DomainError):
    default_message = "راهنما بدون حداقل یک منبع قابل انتشار نیست."
    default_code = "guide_has_no_source"


class GuideAlreadyPublished(DomainError):
    default_message = "این راهنما قبلاً منتشر شده است."
    default_code = "guide_already_published"
    status_code = 409


class GuideNotPublished(DomainError):
    default_message = "این راهنما منتشر نشده است."
    default_code = "guide_not_published"
    status_code = 409


class InvalidStepOrder(DomainError):
    default_message = "فهرست ترتیب باید دقیقاً شامل همه مراحل این راهنما و بدون تکرار باشد."
    default_code = "invalid_step_order"


# ----------------------------------------------------------------- کمکی
def _lock_and_refresh(guide: Guide) -> None:
    """ردیف را قفل می‌کند و وضعیت واقعی را از دیتابیس می‌خواند (نه نسخه کهنه حافظه)."""
    Guide.objects.select_for_update().only("pk").get(pk=guide.pk)
    guide.refresh_from_db(fields=["status", "published_at", "last_verified_at"])


# ----------------------------------------------------------------- قوانین
@transaction.atomic
def publish_guide(*, guide: Guide) -> Guide:
    """انتشار راهنما.

    قانون: بدون حداقل یک Source نمی‌توان منتشر کرد.
    راهنمای تازه منتشرشده منطقاً بررسی‌شده است، پس last_verified_at هم ثبت می‌شود.
    """
    _lock_and_refresh(guide)

    if guide.is_published:
        raise GuideAlreadyPublished()
    if not Source.objects.filter(guide=guide).exists():
        raise GuideHasNoSource()

    guide._mark_published()  # published_at را فقط بار اول تنظیم می‌کند
    guide.last_verified_at = timezone.now()
    guide.save(update_fields=["status", "published_at", "last_verified_at", "updated_at"])
    return guide


@transaction.atomic
def unpublish_guide(*, guide: Guide) -> Guide:
    """بازگرداندن به پیش‌نویس. published_at عمداً پاک نمی‌شود (تاریخ اولین انتشار)."""
    _lock_and_refresh(guide)

    if not guide.is_published:
        raise GuideNotPublished()

    guide.status = Guide.Status.DRAFT
    guide.save(update_fields=["status", "updated_at"])
    return guide


@transaction.atomic
def mark_verified(*, guide: Guide, at: datetime.datetime | None = None) -> Guide:
    """ثبت تاریخ آخرین بررسی اطلاعات (NF8). برای پیش‌نویس هم مجاز است."""
    guide.last_verified_at = at or timezone.now()
    guide.save(update_fields=["last_verified_at", "updated_at"])
    return guide


@transaction.atomic
def reorder_steps(*, guide: Guide, ordered_step_ids: Iterable[int]) -> list[GuideStep]:
    """ترتیب مراحل را بر اساس فهرست شناسه‌ها به ۱..n تغییر می‌دهد.

    فهرست باید دقیقاً همه مراحل همین راهنما را بدون تکرار شامل شود. چون constraint
    یکتایی (guide, order) از نوع DEFERRED است، جابه‌جایی داخل transaction خطا نمی‌دهد.
    """
    ids = list(ordered_step_ids)
    steps = {s.pk: s for s in GuideStep.objects.select_for_update().filter(guide=guide)}

    if len(ids) != len(set(ids)) or set(ids) != set(steps):
        raise InvalidStepOrder()

    now = timezone.now()
    changed: list[GuideStep] = []
    for position, step_id in enumerate(ids, start=1):
        step = steps[step_id]
        if step.order != position:
            step.order = position
            step.updated_at = now  # bulk_update مقدار auto_now را خودش نمی‌گذارد
            changed.append(step)

    if changed:
        GuideStep.objects.bulk_update(changed, ["order", "updated_at"])

    return [steps[step_id] for step_id in ids]
