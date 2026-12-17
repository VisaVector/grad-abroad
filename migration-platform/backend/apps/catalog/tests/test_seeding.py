from io import StringIO

import pytest
from django.core.management import call_command

from apps.catalog import seeding
from apps.catalog.models import (
    Category,
    Country,
    EducationLevel,
    FieldOfStudy,
    MigrationType,
)

pytestmark = pytest.mark.django_db


def test_seed_creates_all_reference_data():
    created = seeding.seed_reference_data()

    assert created == {
        "countries": len(seeding.COUNTRIES),
        "migration_types": len(seeding.MIGRATION_TYPES),
        "categories": len(seeding.CATEGORIES),
        "fields_of_study": len(seeding.FIELDS_OF_STUDY),
        "education_levels": len(seeding.EDUCATION_LEVELS),
    }
    assert Country.objects.count() == len(seeding.COUNTRIES)
    assert MigrationType.objects.count() == len(seeding.MIGRATION_TYPES)
    assert Category.objects.count() == len(seeding.CATEGORIES)
    assert FieldOfStudy.objects.count() == len(seeding.FIELDS_OF_STUDY)
    assert EducationLevel.objects.count() == len(seeding.EDUCATION_LEVELS)


def test_seed_is_idempotent():
    seeding.seed_reference_data()
    second = seeding.seed_reference_data()

    assert set(second.values()) == {0}
    assert Country.objects.count() == len(seeding.COUNTRIES)


def test_seed_does_not_override_admin_changes():
    seeding.seed_reference_data()
    Country.objects.filter(slug="germany").update(name="جمهوری فدرال آلمان", is_active=False)

    seeding.seed_reference_data()

    germany = Country.objects.get(slug="germany")
    assert germany.name == "جمهوری فدرال آلمان"
    assert germany.is_active is False


def test_seed_data_is_internally_consistent():
    simple_sets = (
        seeding.MIGRATION_TYPES,
        seeding.CATEGORIES,
        seeding.FIELDS_OF_STUDY,
        seeding.EDUCATION_LEVELS,
    )
    for rows in simple_sets:
        slugs = [slug for slug, _ in rows]
        names = [name for _, name in rows]
        assert len(set(slugs)) == len(slugs)
        assert len(set(names)) == len(names)

    slugs = [row[0] for row in seeding.COUNTRIES]
    isos = [row[1] for row in seeding.COUNTRIES]
    names = [row[2] for row in seeding.COUNTRIES]
    assert len(set(slugs)) == len(slugs)
    assert len(set(isos)) == len(isos)
    assert len(set(names)) == len(names)
    assert all(len(iso) == 2 and iso.isupper() for iso in isos)


def test_seed_catalog_command_runs_twice():
    call_command("seed_catalog", stdout=StringIO())
    call_command("seed_catalog", stdout=StringIO())

    assert Country.objects.count() == len(seeding.COUNTRIES)