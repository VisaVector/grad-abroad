"""ساخت عبارت‌های جستجو.

این ماژول به models وابسته نیست (models.py آن را برای ایندکس import می‌کند).
"""
import re

from django.contrib.postgres.search import SearchQuery, SearchVector
from django.db.models import F, Func, TextField, Value

from apps.common.text import PERSIAN_SQL_FROM, PERSIAN_SQL_TO, normalize_persian

# فارسی stemmer/dictionary در PostgreSQL ندارد؛ simple فقط توکن‌ساز و lower-case است.
SEARCH_CONFIG = "simple"

MAX_QUERY_LENGTH = 200
MAX_TOKENS = 8
MAX_TOKEN_LENGTH = 50

_TOKEN_RE = re.compile(r"[^\W_]+")  # فقط حرف و رقم


def _normalized(expression):
    """translate(expression, from, to) در سمت دیتابیس؛ معادل normalize_persian."""
    return Func(
        expression,
        Value(PERSIAN_SQL_FROM),
        Value(PERSIAN_SQL_TO),
        function="translate",
        output_field=TextField(),
    )


def guide_search_vector() -> SearchVector:
    """بردار جستجوی راهنما. هم ایندکس GIN و هم کوئری از همین تابع می‌سازند،
    پس عبارتشان یکی است و PostgreSQL از ایندکس استفاده می‌کند."""
    return SearchVector(
        _normalized(F("title")),
        _normalized(F("summary")),
        _normalized(F("body")),
        config=SEARCH_CONFIG,
    )


def build_prefix_query(raw: str | None) -> str | None:
    """متن کاربر را به tsquery خام prefix-and تبدیل می‌کند: «تحص ارشد» -> «تحص:* & ارشد:*».

    فقط حرف و رقم نگه داشته می‌شود، پس هیچ کاراکتر خاص tsquery (& | ! : ( ) ' <) به
    دیتابیس نمی‌رسد و خطای syntax ممکن نیست. اگر چیزی باقی نماند None برمی‌گرداند.
    """
    text = normalize_persian((raw or "")[:MAX_QUERY_LENGTH])
    tokens = [t[:MAX_TOKEN_LENGTH] for t in _TOKEN_RE.findall(text)[:MAX_TOKENS]]
    if not tokens:
        return None
    return " & ".join(f"{token}:*" for token in tokens)


def make_search_query(raw: str | None) -> SearchQuery | None:
    expression = build_prefix_query(raw)
    if expression is None:
        return None
    return SearchQuery(expression, config=SEARCH_CONFIG, search_type="raw")
