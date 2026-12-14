from apps.common.exceptions import DomainError


class GuideHasNoSource(DomainError):
    default_message = "راهنما بدون حداقل یک منبع قابل انتشار نیست."


def publish_guide(guide):
    """قانون: بدون حداقل یک Source نمی‌توان منتشر کرد."""
    raise NotImplementedError


def mark_verified(guide):
    """به‌روزرسانی last_verified_at."""
    raise NotImplementedError


def reorder_steps(guide, ordered_step_ids):
    """تغییر ترتیب مراحل (در یک transaction)."""
    raise NotImplementedError
