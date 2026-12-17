import pytest
from django.db import connection

from apps.common.text import PERSIAN_SQL_FROM, PERSIAN_SQL_TO, normalize_persian
from apps.guides import selectors
from apps.guides.models import Guide
from apps.guides.search import build_prefix_query


# ------------------------------------------------------- ساخت عبارت (بدون DB)
def test_prefix_query_is_normalized_and_anded():
    assert build_prefix_query("  \u0622\u0644\u0645\u0627\u0646   ارشد!! ") == "المان:* & ارشد:*"


def test_prefix_query_converts_digits_and_zwnj():
    assert build_prefix_query("می\u200cخواهم \u06f2\u06f0") == "می:* & خواهم:* & 20:*"


@pytest.mark.parametrize("raw", [None, "", "   ", "'&|!:()<>-_"])
def test_prefix_query_returns_none_without_letters_or_digits(raw):
    assert build_prefix_query(raw) is None


def test_prefix_query_is_limited():
    tokens = build_prefix_query(" ".join(f"w{i}" for i in range(50))).split(" & ")
    assert len(tokens) == 8

    long_token = build_prefix_query("a" * 500).removesuffix(":*")
    assert len(long_token) <= 50


# ---------------------------------------------------------------- با دیتابیس
@pytest.mark.django_db
@pytest.mark.parametrize(
    "text",
    [
               (
            "\u0643\u062a\u0627\u0628\u200c\u064a "
            "\u06f1\u06f2\u06f3 \u0664\u0665\u0666 "
            "\u0622\u0644\u0645\u0627\u0646"
        ),
        "\u0645\u064e\u062f\u0631\u0650\u0633\u0647 \u0627\u0644\u0644\u0640\u0647",
        "Hello World 2025",
    ],
)
def test_sql_normalization_matches_python(text):
    with connection.cursor() as cursor:
        cursor.execute("SELECT translate(%s, %s, %s)", [text, PERSIAN_SQL_FROM, PERSIAN_SQL_TO])
        assert cursor.fetchone()[0] == normalize_persian(text)


@pytest.mark.django_db
def test_gin_index_is_usable_for_search(make_guide):
    make_guide(title="تحصیل در آلمان")
    qs = selectors.search_guides("المان", queryset=Guide.objects.all())

    with connection.cursor() as cursor:
        cursor.execute("SET LOCAL enable_seqscan = off")  # فقط تا پایان transaction تست
        plan = qs.explain()

    # اگر این تست شکست خورد یعنی ایندکس ساخته شده ولی کوئری از آن استفاده نمی‌کند
    assert "guide_search_gin_idx" in plan
