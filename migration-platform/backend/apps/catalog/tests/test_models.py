import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from apps.catalog.models import Category, Country, EducationLevel, FieldOfStudy, MigrationType
from apps.catalog.tests.factories import make

pytestmark = pytest.mark.django_db

SIMPLE_MODELS = [Category, EducationLevel, FieldOfStudy, MigrationType]


@pytest.mark.parametrize("model", SIMPLE_MODELS)
def test_defaults(model):
    obj = model.objects.create(name="الف", slug="a")
    assert obj.is_active is True
    assert obj.sort_order == 0
    assert str(obj) == "الف"


@pytest.mark.parametrize("model", SIMPLE_MODELS)
def test_slug_must_be_unique(model):
    model.objects.create(name="الف", slug="a")
    with pytest.raises(IntegrityError), transaction.atomic():
        model.objects.create(name="ب", slug="a")


@pytest.mark.parametrize("model", SIMPLE_MODELS)
def test_name_must_be_unique(model):
    model.objects.create(name="الف", slug="a")
    with pytest.raises(IntegrityError), transaction.atomic():
        model.objects.create(name="الف", slug="b")


@pytest.mark.parametrize("model", SIMPLE_MODELS + [Country])
def test_default_ordering_is_sort_order_then_name(model):
    make(model, 1, name="ج", sort_order=2)
    make(model, 2, name="ب", sort_order=1)
    make(model, 3, name="الف", sort_order=1)
    assert [o.name for o in model.objects.all()] == ["الف", "ب", "ج"]


def test_country_iso_code_is_normalized_to_uppercase_on_full_clean():
    c = Country(name="آلمان", slug="germany", iso_code="de")
    c.full_clean()
    assert c.iso_code == "DE"


def test_country_iso_code_is_normalized_on_save():
    c = Country.objects.create(name="آلمان", slug="germany", iso_code="de")
    c.refresh_from_db()
    assert c.iso_code == "DE"


@pytest.mark.parametrize("bad", ["D", "DEU", "D1", "1A"])
def test_country_iso_code_rejects_invalid(bad):
    c = Country(name="x", slug="x", iso_code=bad)
    with pytest.raises(ValidationError) as exc:
        c.full_clean()
    assert "iso_code" in exc.value.message_dict


def test_country_iso_code_must_be_unique():
    Country.objects.create(name="آلمان", slug="germany", iso_code="DE")
    with pytest.raises(IntegrityError), transaction.atomic():
        Country.objects.create(name="دیگر", slug="other", iso_code="de")