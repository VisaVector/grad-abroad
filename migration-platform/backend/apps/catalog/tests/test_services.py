import pytest

from apps.catalog import services
from apps.catalog.models import Category
from apps.catalog.tests.factories import make

pytestmark = pytest.mark.django_db


def test_set_active_only_changes_given_queryset():
    a, b, c = (make(Category, i) for i in (1, 2, 3))

    changed = services.set_active(
        queryset=Category.objects.filter(pk__in=[a.pk, b.pk]), is_active=False
    )

    assert changed == 2
    for obj in (a, b, c):
        obj.refresh_from_db()
    assert (a.is_active, b.is_active, c.is_active) == (False, False, True)


def test_set_active_can_reactivate_and_touches_updated_at():
    a = make(Category, 1, is_active=False)
    before = a.updated_at

    services.set_active(queryset=Category.objects.filter(pk=a.pk), is_active=True)

    a.refresh_from_db()
    assert a.is_active is True
    assert a.updated_at > before