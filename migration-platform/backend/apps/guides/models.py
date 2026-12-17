import django
from django.contrib.postgres.indexes import GinIndex
from django.db import models
from django.db.models import Q

from apps.common.models import PublishableModel, TimeStampedModel
from apps.guides.search import guide_search_vector

# در Django 5.1 پارامتر check به condition تغییر نام داد؛ این کد با هر دو نسخه کار می‌کند
_CONDITION_KWARG = "condition" if django.VERSION >= (5, 1) else "check"


class Guide(PublishableModel):
    """Aggregate Root: مراحل (GuideStep) و منابع (Source) فقط از طریق آن مدیریت می‌شوند.

    این مدل هیچ قانون کسب‌وکاری ندارد. انتشار و قوانینش در services.py است.
    """

    class ContentType(models.TextChoices):
        OFFICIAL = "official", "اطلاعات رسمی"
        EXPERIENCE = "experience", "تجربه شخصی"

    title = models.CharField("عنوان", max_length=200)
    slug = models.SlugField("شناسه URL", max_length=220, unique=True)
    summary = models.CharField("خلاصه", max_length=500)
    body = models.TextField("متن")
    content_type = models.CharField(
        "نوع محتوا",
        max_length=12,
        choices=ContentType.choices,
        default=ContentType.OFFICIAL,
        db_index=True,
    )

    country = models.ForeignKey(
        "catalog.Country",
        verbose_name="کشور",
        on_delete=models.PROTECT,
        related_name="guides",
    )
    category = models.ForeignKey(
        "catalog.Category",
        verbose_name="دسته‌بندی",
        on_delete=models.PROTECT,
        related_name="guides",
    )
    migration_type = models.ForeignKey(
        "catalog.MigrationType",
        verbose_name="نوع مهاجرت",
        on_delete=models.PROTECT,
        related_name="guides",
    )
    fields_of_study = models.ManyToManyField(
        "catalog.FieldOfStudy",
        verbose_name="رشته‌های تحصیلی",
        related_name="guides",
        blank=True,
    )
    education_levels = models.ManyToManyField(
        "catalog.EducationLevel",
        verbose_name="مقاطع تحصیلی",
        related_name="guides",
        blank=True,
    )

    last_verified_at = models.DateTimeField("آخرین بررسی اطلاعات", null=True, blank=True)

    class Meta:
        verbose_name = "راهنما"
        verbose_name_plural = "راهنماها"
        ordering = [models.F("published_at").desc(nulls_last=True), "-created_at"]
        indexes = [
            models.Index(fields=["status", "-published_at"], name="guide_status_pub_idx"),
            # جستجوی متنی (تسک ۹): عبارت نرمال‌شده فارسی روی عنوان، خلاصه و متن
            GinIndex(guide_search_vector(), name="guide_search_gin_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                name="guide_published_requires_published_at",
                **{
                    _CONDITION_KWARG: Q(status=PublishableModel.Status.DRAFT.value)
                    | Q(published_at__isnull=False)
                },
            ),
        ]

    def __str__(self) -> str:
        return self.title


class GuideStep(TimeStampedModel):
    """یک مرحله از نقشه راه (Roadmap) راهنما."""

    guide = models.ForeignKey(
        Guide,
        verbose_name="راهنما",
        on_delete=models.CASCADE,
        related_name="steps",
    )
    order = models.PositiveIntegerField("ترتیب")
    title = models.CharField("عنوان", max_length=200)
    description = models.TextField("توضیح")

    class Meta:
        verbose_name = "مرحله"
        verbose_name_plural = "مراحل"
        ordering = ("order",)
        constraints = [
            # DEFERRED: چک یکتایی تا commit عقب می‌افتد تا جابه‌جایی ترتیب‌ها
            # داخل یک transaction (reorder_steps) خطا ندهد.
            models.UniqueConstraint(
                fields=["guide", "order"],
                name="uniq_step_order_per_guide",
                deferrable=models.Deferrable.DEFERRED,
            ),
        ]

    def __str__(self) -> str:
        return f"{self.order}. {self.title}"


class Source(TimeStampedModel):
    """منبع رسمی اطلاعات راهنما (NF8: دقت و تازگی اطلاعات)."""

    guide = models.ForeignKey(
        Guide,
        verbose_name="راهنما",
        on_delete=models.CASCADE,
        related_name="sources",
    )
    title = models.CharField("عنوان", max_length=200)
    url = models.URLField("آدرس", max_length=500)
    publisher = models.CharField("ناشر", max_length=150, blank=True)
    accessed_at = models.DateField("تاریخ دسترسی")

    class Meta:
        verbose_name = "منبع"
        verbose_name_plural = "منابع"
        ordering = ("-accessed_at",)
        constraints = [
            models.UniqueConstraint(fields=["guide", "url"], name="uniq_source_url_per_guide"),
        ]

    def __str__(self) -> str:
        return self.title
