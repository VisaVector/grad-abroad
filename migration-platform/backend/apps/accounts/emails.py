"""متن ایمیل‌های حساب کاربری. فقط متن می‌سازد و چیزی نمی‌فرستد."""

from urllib.parse import urlencode

from django.conf import settings


def _link(path: str, **params: str) -> str:
    return f"{settings.FRONTEND_URL.rstrip('/')}{path}?{urlencode(params)}"


def _greeting(user) -> str:
    return f"{user.first_name or 'کاربر'} عزیز،"


def verification_email(*, user, token: str) -> tuple[str, str]:
    days = max(settings.EMAIL_VERIFICATION_MAX_AGE // 86400, 1)
    body = (
        f"{_greeting(user)}\n\n"
        "برای تأیید ایمیل خود روی لینک زیر بزنید:\n"
        f"{_link('/verify-email', token=token)}\n\n"
        f"این لینک {days} روز اعتبار دارد. اگر شما ثبت‌نام نکرده‌اید، این پیام را نادیده بگیرید.\n"
    )
    return "تأیید ایمیل", body


def password_reset_email(*, user, uid: str, token: str) -> tuple[str, str]:
    minutes = max(settings.PASSWORD_RESET_TIMEOUT // 60, 1)
    body = (
        f"{_greeting(user)}\n\n"
        "برای انتخاب رمز عبور جدید روی لینک زیر بزنید:\n"
        f"{_link('/reset-password', uid=uid, token=token)}\n\n"
        f"این لینک {minutes} دقیقه اعتبار دارد و فقط یک بار قابل استفاده است. "
        "اگر شما درخواست نداده‌اید، این پیام را نادیده بگیرید؛ رمز شما تغییری نمی‌کند.\n"
    )
    return "بازیابی رمز عبور", body
