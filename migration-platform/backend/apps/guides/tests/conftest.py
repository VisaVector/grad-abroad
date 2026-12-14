import itertools

import pytest

from apps.catalog.models import Category, Country, EducationLevel, FieldOfStudy, MigrationType
from apps.guides.models import Guide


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
def migration_type(db):
    return MigrationType.objects.create(name="تحصیلی", slug="study")


@pytest.fixture
def field_of_study(db):
    return FieldOfStudy.objects.create(name="مهندسی کامپیوتر", slug="computer-engineering")


@pytest.fixture
def education_level(db):
    return EducationLevel.objects.create(name="کارشناسی ارشد", slug="master")


@pytest.fixture
def make_guide(country, category, migration_type):
    """سازنده راهنما با مقادیر پیش‌فرض؛ هر پارامتر قابل override است."""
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