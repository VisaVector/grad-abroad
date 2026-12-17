"""ساخت و بررسی توکن‌های تأیید ایمیل و بازیابی رمز (بدون عملیات نوشتاری)."""

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from .models import User

EMAIL_SALT = "accounts.email-verification"


def make_email_token(user: User) -> str:
    return signing.dumps({"uid": user.pk, "email": user.email}, salt=EMAIL_SALT)


def read_email_token(token: str) -> tuple[int, str]:
    """(شناسه، ایمیل) را برمی‌گرداند یا signing.BadSignature (شامل انقضا) پرتاب می‌کند."""
    data = signing.loads(token, salt=EMAIL_SALT, max_age=settings.EMAIL_VERIFICATION_MAX_AGE)
    try:
        return int(data["uid"]), str(data["email"])
    except (KeyError, TypeError, ValueError) as exc:
        raise signing.BadSignature("malformed payload") from exc


def make_password_reset_parts(user: User) -> tuple[str, str]:
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    return uid, default_token_generator.make_token(user)


def get_user_for_password_reset(*, uid: str, token: str, for_update: bool = False) -> User | None:
    try:
        pk = int(force_str(urlsafe_base64_decode(uid)))
    except (TypeError, ValueError, OverflowError, UnicodeDecodeError):
        return None
    manager = User.objects.select_for_update() if for_update else User.objects
    user = manager.filter(pk=pk, is_active=True).first()
    if user is None or not default_token_generator.check_token(user, token):
        return None
    return user
