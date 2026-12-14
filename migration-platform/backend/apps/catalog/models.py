from django.core.validators import RegexValidator
from django.db import models

from apps.common.models import TimeStampedModel


class ReferenceModel(TimeStampedModel):
    """پایه مشترک داده‌های مرجع. حذف فیزیکی نداریم، فقط is_active=False."""

    name = models.CharField("نام", max_length=120, unique=True)
    slug = models.SlugField("شناسه URL", max_length=140, unique=True)
    is_active = models.BooleanField("فعال", default=True, db_index=True)
    sort_order = models.PositiveIntegerField("ترتیب نمایش", default=0)

    class Meta:
        abstract = True
        ordering = ("sort_order", "name")

    def __str__(self) -> str:
        return self.name


class Country(ReferenceModel):
    iso_code = models.CharField(
        "کد ISO",
        max_length=2,
        unique=True,
        validators=[RegexValidator(r"^[A-Z]{2}$", "کد ISO باید دو حرف انگلیسی بزرگ باشد.")],
    )
    name_en = models.CharField("نام انگلیسی", max_length=120, blank=True)

    class Meta(ReferenceModel.Meta):
        verbose_name = "کشور"
        verbose_name_plural = "کشورها"

    def clean_fields(self, exclude=None):
        # نرمال‌سازی قبل از اعتبارسنجی، تا "de" در ادمین به "DE" تبدیل شود
        if self.iso_code:
            self.iso_code = self.iso_code.strip().upper()
        super().clean_fields(exclude=exclude)

    def save(self, *args, **kwargs):
        if self.iso_code:
            self.iso_code = self.iso_code.strip().upper()
        super().save(*args, **kwargs)


class MigrationType(ReferenceModel):
    class Meta(ReferenceModel.Meta):
        verbose_name = "نوع مهاجرت"
        verbose_name_plural = "انواع مهاجرت"


class Category(ReferenceModel):
    class Meta(ReferenceModel.Meta):
        verbose_name = "دسته‌بندی"
        verbose_name_plural = "دسته‌بندی‌ها"


class FieldOfStudy(ReferenceModel):
    class Meta(ReferenceModel.Meta):
        verbose_name = "رشته تحصیلی"
        verbose_name_plural = "رشته‌های تحصیلی"


class EducationLevel(ReferenceModel):
    class Meta(ReferenceModel.Meta):
        verbose_name = "مقطع تحصیلی"
        verbose_name_plural = "مقاطع تحصیلی"