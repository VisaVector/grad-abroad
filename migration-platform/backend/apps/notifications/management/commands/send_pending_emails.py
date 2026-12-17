from django.core.management.base import BaseCommand

from apps.notifications import services


class Command(BaseCommand):
    help = "ایمیل‌های در صف را می‌فرستد (worker هر دقیقه اجرا می‌کند). بدون کار، خروجی ندارد."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=50)
        parser.add_argument(
            "--purge-days",
            type=int,
            default=0,
            help="ایمیل‌های ارسال‌شده‌ی قدیمی‌تر از این تعداد روز پاک شوند (۰ = غیرفعال).",
        )

    def handle(self, *args, **options):
        result = services.send_pending(limit=options["limit"])
        if result.attempted:
            self.stdout.write(f"{result.sent} از {result.attempted} ایمیل ارسال شد.")
        if options["purge_days"] > 0:
            deleted = services.purge_sent(older_than_days=options["purge_days"])
            if deleted:
                self.stdout.write(f"{deleted} ایمیل قدیمی پاک شد.")
