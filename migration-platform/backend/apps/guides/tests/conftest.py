import datetime
import itertools

import pytest
from django.utils import timezone

from apps.catalog.models import Category, Country, EducationLevel, FieldOfStudy, MigrationType
from apps.guides.models import Guide, GuideStep, Source


@pytest.fixture
def country(db):
    return Country.objects.create(name="آلمان", slug="germany", iso_code="DE", name_en="Germany")


@pytest.fixture
def other_country(db):
    return Country.objects.create(name="کانادا", slug="canada", iso_code="CA", name_en="Canada")


@pytest.fixture
def category(db):
    return Category.objects.create(name="پذیرش", slug="admission")


@pytest.fixture
def other_category(db):
    return Category.objects.create(name="ویزا", slug="visa")


@pytest.fixture
def migration_type(db):
    return MigrationType.objects.create(name="تحصیلی", slug="study")


@pytest.fixture
def other_migration_type(db):
    return MigrationType.objects.create(name="کاری", slug="work")


@pytest.fixture
def field_of_study(db):
    return FieldOfStudy.objects.create(name="مهندسی کامپیوتر", slug="computer-engineering")


@pytest.fixture
def education_level(db):
    return EducationLevel.objects.create(name="کارشناسی ارشد", slug="master")


@pytest.fixture
def make_guide(country, category, migration_type):
    """سازنده راهنما (پیش‌نویس) با مقادیر پیش‌فرض؛ هر پارامتر قابل override است."""
    counter = itertools.count(1)

    def _make(**overrides):
        n = next(counter)
        data = {
            "title": f"راهنما {n}",
            "slug": f"guide-{n}",
            "summary": "خلاصه",
            "body": "متن",
            "country": country,
            "category": category,
            "migration_type": migration_type,
        }
        data.update(overrides)
        return Guide.objects.create(**data)

    return _make


@pytest.fixture
def make_published_guide(make_guide):
    """راهنمای منتشرشده. عمداً مستقیم ساخته می‌شود (بدون services) تا تست selectors/API
    به قوانین انتشار وابسته نباشد."""

    def _make(**overrides):
        now = timezone.now()
        data = {
            "status": Guide.Status.PUBLISHED,
            "published_at": now,
            "last_verified_at": now,
        }
        data.update(overrides)
        return make_guide(**data)

    return _make


@pytest.fixture
def make_step():
    def _make(guide, **overrides):
        data = {
            "guide": guide,
            "order": guide.steps.count() + 1,
            "title": "مرحله",
            "description": "توضیح",
        }
        data.update(overrides)
        return GuideStep.objects.create(**data)

    return _make


@pytest.fixture
def make_source():
    counter = itertools.count(1)

    def _make(guide, **overrides):
        n = next(counter)
        data = {
            "guide": guide,
            "title": f"منبع {n}",
            "url": f"https://example.com/source-{n}",
            "publisher": "DAAD",
            "accessed_at": datetime.date(2025, 1, 15),
        }
        data.update(overrides)
        return Source.objects.create(**data)

    return _make
