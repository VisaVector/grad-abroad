from django.contrib.postgres.search import SearchRank
from django.db.models import Prefetch, QuerySet

from apps.catalog import selectors as catalog_selectors
from apps.guides.models import Guide
from apps.guides.search import guide_search_vector, make_search_query


def list_published_guides() -> QuerySet[Guide]:
    """راهنماهای قابل نمایش برای عموم، تازه‌ترین اول.

    راهنمایی که کشور، دسته یا نوع مهاجرتش غیرفعال شده پنهان است (NF11).
    FKهای لازم برای کارت لیست با select_related آورده می‌شوند (بدون N+1).
    """
    return (
        Guide.objects.filter(
            status=Guide.Status.PUBLISHED,
            country__is_active=True,
            category__is_active=True,
            migration_type__is_active=True,
        )
        .select_related("country", "category", "migration_type")
        .order_by("-published_at", "-id")
    )


def get_published_guide(slug: str) -> Guide:
    """جزئیات کامل یک راهنما. اگر منتشرشده و قابل نمایش نباشد Guide.DoesNotExist می‌دهد.

    رشته‌ها و مقاطع غیرفعال در خروجی نمی‌آیند. مراحل و منابع با ترتیب Meta می‌آیند.
    """
    return (
        list_published_guides()
        .prefetch_related(
            "steps",
            "sources",
            Prefetch("fields_of_study", queryset=catalog_selectors.list_active_fields_of_study()),
            Prefetch("education_levels", queryset=catalog_selectors.list_active_education_levels()),
        )
        .get(slug=slug)
    )


def search_guides(q: str | None, *, queryset: QuerySet[Guide] | None = None) -> QuerySet[Guide]:
    """جستجوی متنی (عنوان، خلاصه، متن) با نرمال‌سازی فارسی و تطبیق پیشوندی.

    نتیجه بر اساس ارتباط (rank) مرتب است. اگر queryset داده نشود، فقط راهنماهای
    منتشرشده جستجو می‌شوند. ورودی بدون حرف/رقم نتیجه خالی می‌دهد.
    """
    base = list_published_guides() if queryset is None else queryset
    query = make_search_query(q)
    if query is None:
        return base.none()

    vector = guide_search_vector()
    return (
        base.annotate(search=vector, rank=SearchRank(vector, query))
        .filter(search=query)
        .order_by("-rank", "-published_at", "-id")
    )
