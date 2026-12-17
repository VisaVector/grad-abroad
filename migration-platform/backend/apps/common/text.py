"""نرمال‌سازی متن فارسی برای جستجو.

یک جدول نگاشت، منبع واحد است: هم برای Python (normalize_persian) و هم برای تابع translate
در PostgreSQL (PERSIAN_SQL_FROM/TO). اگر جدول را تغییر دهید، makemigrations برای ایندکس
جستجو یک migration جدید می‌سازد و ایندکس دوباره ساخته می‌شود؛ همین باعث می‌شود
ایندکس و کوئری هیچ‌وقت ناهماهنگ نشوند.
"""

# نگاشت یک‌به‌یک (کاراکتر -> جایگزین)
_REPLACEMENTS: dict[str, str] = {
    "\u064a": "\u06cc",  # ي عربی -> ی
    "\u0649": "\u06cc",  # ى -> ی
    "\u0643": "\u06a9",  # ك عربی -> ک
    "\u0629": "\u0647",  # ة -> ه
    "\u06c0": "\u0647",  # ۀ -> ه
    "\u0623": "\u0627",  # أ -> ا
    "\u0625": "\u0627",  # إ -> ا
    "\u0622": "\u0627",  # آ -> ا (تا «المان» و «آلمان» یکی شوند)
    "\u200c": " ",  # نیم‌فاصله -> فاصله
}
for _i in range(10):
    _REPLACEMENTS[chr(0x0660 + _i)] = str(_i)  # ارقام عربی-هندی
    _REPLACEMENTS[chr(0x06F0 + _i)] = str(_i)  # ارقام فارسی

# کاراکترهایی که حذف می‌شوند
_DELETIONS: tuple[str, ...] = (
    "\u0640",  # کشیده (ـ)
    *(chr(c) for c in range(0x064B, 0x0660)),  # اعراب (فتحه، کسره، تشدید، ...)
    "\u0670",  # الف خنجری
    "\u200d",  # ZWJ
    "\u200e",  # LRM
    "\u200f",  # RLM
)

_TABLE = str.maketrans({**_REPLACEMENTS, **dict.fromkeys(_DELETIONS)})

# معادل برای translate(text, from, to) در PostgreSQL: کاراکترهای بیش‌ازحد در from حذف می‌شوند
PERSIAN_SQL_FROM = "".join(_REPLACEMENTS) + "".join(_DELETIONS)
PERSIAN_SQL_TO = "".join(_REPLACEMENTS.values())


def normalize_persian(text: str) -> str:
    """ی/ي، ک/ك، آ/ا، ارقام فارسی و عربی، نیم‌فاصله و اعراب را یکسان می‌کند."""
    return text.translate(_TABLE)
