"""داده‌ی نمونه برای توسعه و دمو (فقط dev/staging).

هشدار: محتوا عمداً کلی است و برچسب «نمونه» دارد. این کد هرگز نباید در
production اجرا شود؛ اطلاعات واقعی باید از ادمین و با منبع رسمی وارد شوند (NF8).
"""
import datetime

from dataclasses import dataclass

from django.db import models, transaction
from django.utils import timezone

from apps.catalog import seeding
from apps.catalog.models import Category, Country, EducationLevel, FieldOfStudy, MigrationType

from . import services
from .models import Guide, GuideStep, Source

DISCLAIMER = (
    "\n\nتوجه: این متن نمونه‌ی آزمایشی برای نمایش قابلیت‌های سامانه است "
    "و نباید برای تصمیم‌گیری استفاده شود."
)


@dataclass(frozen=True)
class DemoGuide:
    slug: str
    title: str
    summary: str
    body: str
    country: str
    category: str
    migration_type: str
    content_type: str
    fields: tuple[str, ...]
    levels: tuple[str, ...]
    steps: tuple[tuple[str, str], ...]  # (title, description)
    sources: tuple[tuple[str, str, str], ...]  # (title, url, publisher)
    publish: bool = True


DEMO_GUIDES: tuple[DemoGuide, ...] = (
    DemoGuide(
        slug="germany-study-admission-demo",
        title="[نمونه] مراحل کلی پذیرش تحصیلی در آلمان",
        summary="نمونه‌ای از راهنمای رسمی با مراحل، منبع و تاریخ بررسی.",
        body=(
            "پذیرش در دانشگاه‌های آلمان از مسیر پورتال خود دانشگاه یا سامانه‌های "
            "مرکزی انجام می‌شود. شرایط هر برنامه را همیشه از وب‌سایت دانشگاه بررسی کنید."
        ),
        country="germany",
        category="admission",
        migration_type="study",
        content_type="official",
        fields=("computer-engineering",),
        levels=("master",),
        steps=(
            ("جست‌وجوی برنامه‌ی تحصیلی", "برنامه‌های مناسب را در پایگاه‌های رسمی مانند DAAD پیدا کنید."),
            ("بررسی شرایط پذیرش", "شرایط زبان، معدل و مدارک را در وب‌سایت دانشگاه بخوانید."),
            ("آماده‌سازی مدارک", "مدارک را طبق فهرست دانشگاه آماده و در صورت نیاز ترجمه کنید."),
            ("ثبت درخواست", "درخواست را از مسیری که دانشگاه تعیین کرده ثبت کنید."),
        ),
        sources=(("پایگاه برنامه‌های تحصیلی DAAD", "https://www.daad.de/en/", "DAAD"),),
    ),
    DemoGuide(
        slug="canada-study-permit-demo",
        title="[نمونه] مجوز تحصیل در کانادا",
        summary="نمونه‌ی راهنمای ویزای تحصیلی با ارجاع به منبع رسمی دولت کانادا.",
        body=(
            "برای تحصیل در کانادا معمولاً ابتدا باید پذیرش یک مؤسسه‌ی مجاز را داشته باشید. "
            "شرایط دقیق و به‌روز را فقط از منبع رسمی دولت کانادا بخوانید."
        ),
        country="canada",
        category="visa",
        migration_type="study",
        content_type="official",
        fields=("management",),
        levels=("bachelor", "master"),
        steps=(
            ("دریافت پذیرش", "پذیرش را از یک مؤسسه‌ی آموزشی مجاز دریافت کنید."),
            ("بررسی شرایط رسمی", "راهنمای رسمی IRCC را برای مدارک موردنیاز بخوانید."),
            ("ثبت درخواست", "درخواست را از مسیر رسمی دولت کانادا ثبت کنید."),
        ),
        sources=(
            (
                "راهنمای رسمی مهاجرت کانادا",
                "https://www.canada.ca/en/immigration-refugees-citizenship.html",
                "IRCC",
            ),
        ),
    ),
    DemoGuide(
        slug="germany-student-living-experience-demo",
        title="[نمونه] تجربه‌ی زندگی دانشجویی در آلمان",
        summary="نمونه‌ی محتوای «تجربه‌ی شخصی» که جدا از اطلاعات رسمی نمایش داده می‌شود.",
        body=(
            "این متن نمونه‌ی یک تجربه‌ی شخصی است و با اطلاعات رسمی جدا برچسب می‌خورد. "
            "هزینه‌ها و شرایط هر شهر متفاوت است و باید از منابع رسمی راستی‌آزمایی شود."
        ),
        country="germany",
        category="living-costs",
        migration_type="study",
        content_type="experience",
        fields=("computer-engineering",),
        levels=("bachelor", "master"),
        steps=(),
        sources=(("اطلاعات عمومی تحصیل در آلمان", "https://www.study-in-germany.de/en/", "DAAD"),),
    ),
    DemoGuide(
        slug="australia-skilled-migration-demo",
        title="[نمونه] مهاجرت مهارتی به استرالیا (پیش‌نویس)",
        summary="این راهنما عمداً پیش‌نویس می‌ماند تا عدم نمایش آن در API دیده شود.",
        body="پیش‌نویس نمونه؛ هنوز بازبینی و منتشر نشده است.",
        country="australia",
        category="visa",
        migration_type="skilled-migration",
        content_type="official",
        fields=("electrical-engineering",),
        levels=("bachelor",),
        steps=(),
        sources=(("وزارت امور داخله‌ی استرالیا", "https://immi.homeaffairs.gov.au/", "Home Affairs"),),
        publish=False,
    ),
)


def _accessed_value():
    """نوع فیلد accessed_at (تاریخ یا تاریخ‌وزمان) را رعایت می‌کند."""
    field = Source._meta.get_field("accessed_at")
    now = timezone.now()
    return now if isinstance(field, models.DateTimeField) else now.date()


@transaction.atomic
def seed_demo_guides() -> list[str]:
    """راهنماهای نمونه را می‌سازد. slugهای تازه‌ساخته‌شده را برمی‌گرداند."""
    seeding.seed_reference_data()
    created: list[str] = []
    for demo in DEMO_GUIDES:
        if Guide.objects.filter(slug=demo.slug).exists():
            continue
        guide = Guide.objects.create(
            title=demo.title,
            slug=demo.slug,
            summary=demo.summary,
            body=demo.body + DISCLAIMER,
            content_type=demo.content_type,
            country=Country.objects.get(slug=demo.country),
            category=Category.objects.get(slug=demo.category),
            migration_type=MigrationType.objects.get(slug=demo.migration_type),
        )
        guide.fields_of_study.set(FieldOfStudy.objects.filter(slug__in=demo.fields))
        guide.education_levels.set(EducationLevel.objects.filter(slug__in=demo.levels))
        for order, (title, description) in enumerate(demo.steps, start=1):
            GuideStep.objects.create(
                guide=guide, order=order, title=title, description=description
            )
        for title, url, publisher in demo.sources:
            Source.objects.create(
                guide=guide,
                title=title,
                url=url,
                publisher=publisher,
                accessed_at=_accessed_value(),
            )
        if demo.publish:
            services.publish_guide(guide=guide)
        created.append(demo.slug)
    return created