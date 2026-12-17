import os


from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

import datetime


from apps.accounts.models import User


class Command(BaseCommand):
    help = "ادمین اولیه را از DJANGO_SUPERUSER_* می‌سازد (idempotent؛ اگر ابرکاربر هست کاری نمی‌کند)."

    def handle(self, *args, **options):
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "admin").strip() or "admin"

        if not (email and password):
            self.stdout.write("متغیرهای ادمین اولیه تنظیم نشده؛ رد شد.")
            return
        if User.objects.filter(is_superuser=True).exists():
            self.stdout.write("ابرکاربر از قبل وجود دارد؛ تغییری داده نشد.")
            return

        try:
            password_validation.validate_password(password, user=User(username=username, email=email))
        except ValidationError as exc:
            raise CommandError("رمز ادمین ضعیف است: " + " ".join(exc.messages)) from exc

        User.objects.create_superuser(
            username=username,
            email=email,
            password=password,
            email_verified_at=timezone.now(),
        )
        self.stdout.write(self.style.SUCCESS("ادمین اولیه ساخته شد."))