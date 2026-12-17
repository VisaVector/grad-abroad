from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.guides import demo_seed


class Command(BaseCommand):
    help = "راهنماهای نمونه می‌سازد (فقط dev/staging؛ در production نیاز به --force دارد)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="اجرا با DEBUG=False (مثلاً staging).",
        )

    def handle(self, *args, **options):
        if not settings.DEBUG and not options["force"]:
            raise CommandError(
                "این دستور فقط برای محیط توسعه است. "
                "برای staging از --force استفاده کنید و هرگز در production اجرا نکنید."
            )
        created = demo_seed.seed_demo_guides()
        if created:
            self.stdout.write(self.style.SUCCESS(f"{len(created)} راهنمای نمونه ساخته شد."))
        else:
            self.stdout.write("راهنمای نمونه از قبل وجود دارد؛ تغییری داده نشد.")