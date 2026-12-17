from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Lower

from apps.common.models import TimeStampedModel

PHONE_VALIDATOR = RegexValidator(
    r"^\+?[0-9]{7,15}$",
    "شماره تلفن باید ۷ تا ۱۵ رقم باشد (با + اختیاری در ابتدا).",
)


class Role(models.TextChoices):
    APPLICANT = "applicant", "متقاضی"
    ADVISOR = "advisor", "مشاور"
    ADMIN = "admin", "مدیر"


class User(AbstractUser):
    role = models.CharField("نقش", max_length=20, choices=Role.choices, default=Role.APPLICANT)
    email_verified_at = models.DateTimeField("زمان تأیید ایمیل", null=True, blank=True)

    class Meta(AbstractUser.Meta):
        constraints = [
            models.UniqueConstraint(
                Lower("email"),
                condition=~models.Q(email=""),
                name="uniq_user_email_ci",
            ),
            models.CheckConstraint(
                condition=models.Q(role__in=Role.values),
                name="user_role_valid",
            ),
        ]
        indexes = [models.Index(fields=["role"], name="user_role_idx")]

    def save(self, *args, **kwargs):
        self.email = (self.email or "").strip().lower()
        if self.is_superuser:
            self.role = Role.ADMIN  # ابرکاربر همیشه مدیر است
        super().save(*args, **kwargs)

    @property
    def is_email_verified(self) -> bool:
        return self.email_verified_at is not None

    @property
    def has_admin_role(self) -> bool:
        return self.role == Role.ADMIN or self.is_superuser

    @property
    def is_advisor(self) -> bool:
        return self.role == Role.ADVISOR


class Profile(TimeStampedModel):
    class Language(models.TextChoices):
        FA = "fa", "فارسی"
        EN = "en", "English"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    phone_number = models.CharField(
        "تلفن", max_length=20, blank=True, validators=[PHONE_VALIDATOR]
    )
    city = models.CharField("شهر", max_length=100, blank=True)
    bio = models.TextField("درباره‌ی من", max_length=1000, blank=True)
    preferred_language = models.CharField(
        "زبان", max_length=5, choices=Language.choices, default=Language.FA
    )

    def __str__(self) -> str:
        return f"Profile<{self.user_id}>"
