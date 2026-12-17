"""عملیات نوشتاری حساب کاربری: ثبت‌نام، نشست‌ها (JWT)، رمز، پروفایل، نقش و تأیید ایمیل."""

import logging
import uuid
from collections.abc import Mapping

from django.contrib.auth import password_validation
from django.core import signing
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.tokens import RefreshToken

from apps.common.exceptions import DomainError
from apps.notifications import services as notifications

from . import emails, tokens
from .models import Profile, Role, User
from .signals import user_registered

logger = logging.getLogger(__name__)


# ---------- خطاها ----------


class EmailAlreadyRegistered(DomainError):
    default_message = "این ایمیل قبلاً ثبت‌نام کرده است."
    default_code = "email_already_registered"
    status_code = 409


class InvalidOldPassword(DomainError):
    default_message = "رمز عبور فعلی نادرست است."
    default_code = "invalid_old_password"
    status_code = 400


class NotAllowed(DomainError):
    default_message = "شما اجازه‌ی انجام این کار را ندارید."
    default_code = "not_allowed"
    status_code = 403


class InvalidRole(DomainError):
    default_message = "نقش انتخاب‌شده معتبر نیست."
    default_code = "invalid_role"
    status_code = 400


class CannotChangeRole(DomainError):
    default_message = "تغییر نقش این کاربر مجاز نیست."
    default_code = "cannot_change_role"
    status_code = 400


class InvalidOrExpiredLink(DomainError):
    default_message = "لینک نامعتبر است یا منقضی شده است."
    default_code = "invalid_or_expired_link"
    status_code = 400


class WeakPassword(DomainError):
    default_message = "رمز عبور به‌اندازه‌ی کافی قوی نیست."
    default_code = "weak_password"
    status_code = 400


# ---------- ثبت‌نام و نشست‌ها ----------


def _generate_username() -> str:
    # ورود با ایمیل است؛ username فقط برای سازگاری با جنگو یکتا ساخته می‌شود.
    return f"u{uuid.uuid4().hex[:24]}"


def _announce_registration(user: User) -> None:
    for _receiver, result in user_registered.send_robust(sender=User, user=user):
        if isinstance(result, Exception):
            logger.error("user_registered receiver failed", exc_info=result)


def register_user(*, email: str, password: str, first_name: str = "", last_name: str = "") -> User:
    email = email.strip().lower()
    if User.objects.filter(email__iexact=email).exists():
        raise EmailAlreadyRegistered()

    user = User(
        username=_generate_username(),
        email=email,
        first_name=first_name,
        last_name=last_name,
    )
    user.set_password(password)
    try:
        with transaction.atomic():
            user.save()
    except IntegrityError as exc:  # مسابقه‌ی دو ثبت‌نام هم‌زمان با یک ایمیل
        raise EmailAlreadyRegistered() from exc

    transaction.on_commit(lambda: _announce_registration(user))
    return user


def logout(*, refresh_token: str) -> None:
    """idempotent است: توکن نامعتبر/باطل‌شده هم خطا نمی‌دهد."""
    try:
        RefreshToken(refresh_token).blacklist()
    except TokenError:
        return


def revoke_all_sessions(*, user: User) -> None:
    active = OutstandingToken.objects.filter(user=user, blacklistedtoken__isnull=True)
    BlacklistedToken.objects.bulk_create(
        [BlacklistedToken(token=token) for token in active],
        ignore_conflicts=True,
    )


@transaction.atomic
def change_password(*, user: User, old_password: str, new_password: str) -> None:
    if not user.check_password(old_password):
        raise InvalidOldPassword()
    user.set_password(new_password)
    user.save(update_fields=["password"])
    revoke_all_sessions(user=user)


# ---------- تأیید ایمیل ----------


def send_verification_email(*, user: User) -> bool:
    """ایمیل تأیید را در صف می‌گذارد. اگر ایمیل قبلاً تأیید شده باشد کاری نمی‌کند."""
    if user.is_email_verified or not user.email:
        return False
    subject, body = emails.verification_email(user=user, token=tokens.make_email_token(user))
    notifications.enqueue_email(to_email=user.email, subject=subject, body=body)
    return True


@transaction.atomic
def verify_email(*, token: str) -> User:
    """idempotent: تأیید دوباره با همان توکن خطا نمی‌دهد و زمان تأیید را عوض نمی‌کند."""
    try:
        uid, email = tokens.read_email_token(token)
    except signing.BadSignature as exc:
        raise InvalidOrExpiredLink() from exc

    user = User.objects.select_for_update().filter(pk=uid, is_active=True).first()
    if user is None or user.email != email:
        raise InvalidOrExpiredLink()
    if user.email_verified_at is None:
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified_at"])
    return user


# ---------- بازیابی رمز ----------


def request_password_reset(*, email: str) -> None:
    """نتیجه به فراخواننده گزارش نمی‌شود تا وجود ایمیل لو نرود."""
    user = User.objects.filter(email__iexact=email.strip(), is_active=True).first()
    if user is None or not user.email or not user.has_usable_password():
        return
    uid, token = tokens.make_password_reset_parts(user)
    subject, body = emails.password_reset_email(user=user, uid=uid, token=token)
    notifications.enqueue_email(to_email=user.email, subject=subject, body=body)


@transaction.atomic
def reset_password(*, uid: str, token: str, new_password: str) -> None:
    user = tokens.get_user_for_password_reset(uid=uid, token=token, for_update=True)
    if user is None:
        raise InvalidOrExpiredLink()
    try:
        password_validation.validate_password(new_password, user=user)
    except DjangoValidationError as exc:
        raise WeakPassword(" ".join(exc.messages)) from exc

    user.set_password(new_password)
    fields = ["password"]
    if user.email_verified_at is None:  # دریافت لینک از صندوق ایمیل، مالکیت آن را ثابت می‌کند
        user.email_verified_at = timezone.now()
        fields.append("email_verified_at")
    user.save(update_fields=fields)
    revoke_all_sessions(user=user)


# ---------- پروفایل و نقش ----------

USER_PROFILE_FIELDS = ("first_name", "last_name")
PROFILE_FIELDS = ("phone_number", "city", "bio", "preferred_language")


def ensure_profile(*, user: User) -> Profile:
    profile, _ = Profile.objects.get_or_create(user=user)
    return profile


@transaction.atomic
def update_profile(*, user: User, data: Mapping) -> Profile:
    unknown = set(data) - set(USER_PROFILE_FIELDS) - set(PROFILE_FIELDS)
    if unknown:
        raise ValueError(f"فیلد ناشناخته: {sorted(unknown)}")

    profile = ensure_profile(user=user)

    user_fields = [name for name in USER_PROFILE_FIELDS if name in data]
    for name in user_fields:
        setattr(user, name, data[name])
    if user_fields:
        user.save(update_fields=user_fields)

    profile_fields = [name for name in PROFILE_FIELDS if name in data]
    for name in profile_fields:
        setattr(profile, name, data[name])
    if profile_fields:
        profile.save(update_fields=[*profile_fields, "updated_at"])
    return profile


@transaction.atomic
def change_role(*, actor: User, user: User, new_role: str) -> User:
    """فقط مدیر می‌تواند نقش بدهد. نقش از پایگاه داده خوانده می‌شود، پس فوراً اثر می‌کند."""
    if not actor.has_admin_role:
        raise NotAllowed()
    if new_role not in Role.values:
        raise InvalidRole()
    if user.is_superuser:
        raise CannotChangeRole("نقش ابرکاربر قابل تغییر نیست.")
    if actor.pk == user.pk and new_role != Role.ADMIN:
        raise CannotChangeRole("نمی‌توانید نقش مدیریتی خودتان را کاهش دهید.")
    if user.role != new_role:
        user.role = new_role
        user.save(update_fields=["role"])
    return user
