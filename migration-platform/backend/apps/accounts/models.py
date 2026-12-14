from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """کاربر سفارشی (از ابتدا تعریف می‌شود تا مهاجرت بعدی دردسر نشود).
    Guest ذخیره نمی‌شود؛ فقط کاربر احرازهویت‌نشده است."""

    class Role(models.TextChoices):
        USER = "user", "کاربر"
        ADVISOR = "advisor", "مشاور"
        ADMIN = "admin", "مدیر"

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.USER)
