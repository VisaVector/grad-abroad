from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel


class EmailStatus(models.TextChoices):
    PENDING = "pending", "در صف"
    SENT = "sent", "ارسال‌شده"
    FAILED = "failed", "ناموفق"


class OutboxEmail(TimeStampedModel):
    to_email = models.EmailField("گیرنده", max_length=254)
    subject = models.CharField("موضوع", max_length=255)
    body = models.TextField("متن", blank=True)
    status = models.CharField(
        "وضعیت", max_length=10, choices=EmailStatus.choices, default=EmailStatus.PENDING
    )
    attempts = models.PositiveSmallIntegerField("تعداد تلاش", default=0)
    next_attempt_at = models.DateTimeField("تلاش بعدی", default=timezone.now)
    sent_at = models.DateTimeField("زمان ارسال", null=True, blank=True)
    last_error = models.CharField("آخرین خطا", max_length=500, blank=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "ایمیل صف"
        verbose_name_plural = "صف ایمیل‌ها"
        indexes = [
            models.Index(fields=["status", "next_attempt_at"], name="outbox_status_next_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=EmailStatus.values),
                name="outbox_status_valid",
            ),
            models.CheckConstraint(
                condition=~models.Q(status="sent") | models.Q(sent_at__isnull=False),
                name="outbox_sent_has_sent_at",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.subject} → {self.to_email} [{self.status}]"
