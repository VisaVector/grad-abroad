import pytest

from apps.common.text import PERSIAN_SQL_FROM, PERSIAN_SQL_TO, normalize_persian


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("\u0643\u062a\u0627\u0628", "\u06a9\u062a\u0627\u0628"),  # كتاب -> کتاب
        ("\u0639\u0644\u064a", "\u0639\u0644\u06cc"),  # علي -> علی
        ("\u06f1\u06f2\u06f3", "123"),  # ارقام فارسی
        ("\u0664\u0665\u0666", "456"),  # ارقام عربی
            (
            "\u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645",
            "\u0645\u06cc \u062e\u0648\u0627\u0647\u0645",
        ),
        ("\u0622\u0644\u0645\u0627\u0646", "\u0627\u0644\u0645\u0627\u0646"),  # آلمان -> المان
        ("\u0645\u064e\u062f\u0631\u0650\u0633\u0647", "\u0645\u062f\u0631\u0633\u0647"),  # اعراب
        ("\u0627\u0644\u0644\u0640\u0647", "\u0627\u0644\u0644\u0647"),  # کشیده
        ("Hello 2025", "Hello 2025"),
        ("", ""),
    ],
)
def test_normalize_persian(raw, expected):
    assert normalize_persian(raw) == expected


def test_sql_translate_tables_are_consistent():
    # هر کاراکتر جایگزین‌شونده یک جایگزین دارد؛ بقیه حذف می‌شوند (طول from >= to)
    assert len(PERSIAN_SQL_FROM) > len(PERSIAN_SQL_TO)
    assert len(set(PERSIAN_SQL_FROM)) == len(PERSIAN_SQL_FROM)  # بدون کاراکتر تکراری
