from apps.catalog.models import Country


def make(model, n: int, **extra):
    """ساخت سریع یک رکورد مرجع. n بین 1 تا 26 (برای iso_code کشور)."""
    kwargs = {"name": f"نام {n}", "slug": f"item-{n}", **extra}
    if model is Country:
        kwargs.setdefault("iso_code", f"X{chr(64 + n)}")
    return model.objects.create(**kwargs)