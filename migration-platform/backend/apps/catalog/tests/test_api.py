import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.catalog.models import Category, Country, EducationLevel, FieldOfStudy, MigrationType
from apps.catalog.tests.factories import make

pytestmark = pytest.mark.django_db

ENDPOINTS = [
    ("catalog:country-list", Country, "/api/v1/catalog/countries/"),
    ("catalog:migration-type-list", MigrationType, "/api/v1/catalog/migration-types/"),
    ("catalog:category-list", Category, "/api/v1/catalog/categories/"),
    ("catalog:field-of-study-list", FieldOfStudy, "/api/v1/catalog/fields-of-study/"),
    ("catalog:education-level-list", EducationLevel, "/api/v1/catalog/education-levels/"),
]


@pytest.fixture
def client():
    return APIClient()


@pytest.mark.parametrize(("name", "model", "path"), ENDPOINTS)
def test_url_matches_api_contract(name, model, path):
    assert reverse(name) == path


@pytest.mark.parametrize(("name", "model", "path"), ENDPOINTS)
def test_anonymous_can_list(client, name, model, path):
    make(model, 1)

    response = client.get(reverse(name))

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)  # بدون count/next
    assert len(data) == 1


@pytest.mark.parametrize(("name", "model", "path"), ENDPOINTS)
def test_inactive_items_are_hidden(client, name, model, path):
    make(model, 1)
    make(model, 2, is_active=False)

    data = client.get(reverse(name)).json()

    assert [i["slug"] for i in data] == ["item-1"]


@pytest.mark.parametrize(("name", "model", "path"), ENDPOINTS)
def test_write_methods_are_not_allowed(client, name, model, path):
    url = reverse(name)
    for method in (client.post, client.put, client.patch, client.delete):
        response = method(url, {}, format="json")
        assert response.status_code == 405
        assert response.json()["code"] == "method_not_allowed"


@pytest.mark.parametrize(("name", "model", "path"), [e for e in ENDPOINTS if e[1] is not Country])
def test_simple_items_expose_only_slug_and_name(client, name, model, path):
    make(model, 1)

    item = client.get(reverse(name)).json()[0]

    assert set(item) == {"slug", "name"}


def test_country_exposes_iso_code_and_english_name(client):
    make(Country, 1, name_en="Germany", iso_code="DE")

    item = client.get(reverse("catalog:country-list")).json()[0]

    assert set(item) == {"slug", "name", "name_en", "iso_code"}
    assert item["iso_code"] == "DE"
    assert item["name_en"] == "Germany"


def test_internal_id_is_not_exposed(client):
    make(Country, 1)

    item = client.get(reverse("catalog:country-list")).json()[0]

    assert "id" not in item