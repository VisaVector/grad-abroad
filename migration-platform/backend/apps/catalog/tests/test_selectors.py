import pytest

from apps.catalog import selectors
from apps.catalog.models import Category, Country, EducationLevel, FieldOfStudy, MigrationType
from apps.catalog.tests.factories import make

pytestmark = pytest.mark.django_db

CASES = [
    (selectors.list_active_countries, Country),
    (selectors.list_active_migration_types, MigrationType),
    (selectors.list_active_categories, Category),
    (selectors.list_active_fields_of_study, FieldOfStudy),
    (selectors.list_active_education_levels, EducationLevel),
]


@pytest.mark.parametrize(("selector", "model"), CASES)
def test_inactive_items_are_excluded(selector, model):
    active = make(model, 1)
    make(model, 2, is_active=False)

    assert list(selector()) == [active]


@pytest.mark.parametrize(("selector", "model"), CASES)
def test_sort_order_is_respected(selector, model):
    make(model, 1, sort_order=2)
    make(model, 2, sort_order=1)

    assert [o.slug for o in selector()] == ["item-2", "item-1"]


@pytest.mark.parametrize(("selector", "model"), CASES)
def test_returns_queryset_so_callers_can_filter(selector, model):
    make(model, 1)
    make(model, 2)

    assert selector().filter(slug="item-2").count() == 1