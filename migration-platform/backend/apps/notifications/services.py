"""صف ایمیل (Outbox): ثبت در دیتابیس، ارسال بعد از commit، تلاش مجدد توسط worker."""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone

from .models import EmailStatus, OutboxEmail

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 5
# فاصله‌ی تلاش بعدی (دقیقه) بعد از شکست اول، دوم، ...
BACKOFF_MINUTES = (1, 5, 15, 60, 180)


@dataclass(frozen=True)
class SendResult:
    attempted: int
    sent: int


def enqueue_email(*, to_email: str, subject: str, body: str) -> OutboxEmail:
    """ایمیل را در صف ثبت می‌کند. اگر داخل تراکنش باشد، ارسال بعد از commit انجام می‌شود."""
    to_email = to_email.strip()
    validate_email(to_email)
    clean_subject = " ".join(subject.split())[:255]  # جلوگیری از header injection

    email = OutboxEmail.objects.create(to_email=to_email, subject=clean_subject, body=body)
    if settings.NOTIFICATIONS_SEND_INLINE:
        transaction.on_commit(lambda: _deliver_quietly(email.pk))
    return email


def _deliver_quietly(email_id: int) -> None:
    try:
        deliver_email(email_id=email_id)
    except Exception:
        # شکست اینجا نباید درخواست کاربر را خراب کند؛ worker دوباره تلاش می‌کند.
        logger.exception("Inline email delivery crashed (email_id=%s)", email_id)


def _record_failure(email: OutboxEmail, exc: Exception) -> None:
    email.attempts += 1
    email.last_error = f"{type(exc).__name__}: {exc}"[:500]
    if email.attempts >= MAX_ATTEMPTS:
        email.status = EmailStatus.FAILED
    else:
        delay = BACKOFF_MINUTES[min(email.attempts, len(BACKOFF_MINUTES)) - 1]
        email.next_attempt_at = timezone.now() + timedelta(minutes=delay)
    email.save(update_fields=["attempts", "last_error", "status", "next_attempt_at", "updated_at"])
    logger.warning("Email delivery failed (email_id=%s, attempts=%s)", email.pk, email.attempts)


def deliver_email(*, email_id: int) -> bool:
    """یک ایمیل در صف را می‌فرستد. اگر ارسال شد True. قفل ردیف مانع ارسال دوباره‌ی هم‌زمان است."""
    with transaction.atomic():
        email = (
            OutboxEmail.objects.select_for_update(skip_locked=True)
            .filter(pk=email_id, status=EmailStatus.PENDING)
            .first()
        )
        if email is None:
            return False
        try:
            sent = send_mail(
                subject=email.subject,
                message=email.body,
                from_email=None,  # DEFAULT_FROM_EMAIL
                recipient_list=[email.to_email],
                fail_silently=False,
            )
            if sent != 1:
                raise RuntimeError("SMTP backend accepted no message")
        except Exception as exc:
            _record_failure(email, exc)
            return False

        email.status = EmailStatus.SENT
        email.sent_at = timezone.now()
        email.last_error = ""
        email.body = ""  # توکن‌ها بعد از ارسال در دیتابیس نمی‌مانند
        email.save(update_fields=["status", "sent_at", "last_error", "body", "updated_at"])
        return True


def send_pending(*, limit: int = 50, now: datetime | None = None) -> SendResult:
    now = now or timezone.now()
    ids = list(
        OutboxEmail.objects.filter(status=EmailStatus.PENDING, next_attempt_at__lte=now)
        .order_by("next_attempt_at", "id")
        .values_list("id", flat=True)[:limit]
    )
    sent = sum(1 for email_id in ids if deliver_email(email_id=email_id))
    return SendResult(attempted=len(ids), sent=sent)


def requeue_failed(*, queryset: QuerySet[OutboxEmail]) -> int:
    now = timezone.now()
    return queryset.filter(status=EmailStatus.FAILED).update(
        status=EmailStatus.PENDING, attempts=0, next_attempt_at=now, updated_at=now
    )


def purge_sent(*, older_than_days: int) -> int:
    cutoff = timezone.now() - timedelta(days=older_than_days)
    deleted, _ = OutboxEmail.objects.filter(status=EmailStatus.SENT, sent_at__lt=cutoff).delete()
    return deleted
