"""سفر کامل یک بازدیدکننده روی API (قبول‌پذیری MVP، آیتم‌های ۲۷ تا ۳۲ درخواست سیستم)."""

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.catalog.models import Country
from apps.guides import demo_seed, services
from apps.guides.models import Guide

pytestmark = pytest.mark.django_db

LIST_URL = reverse("guides:guide-list")
PUBLISHED = {d.slug for d in demo_seed.DEMO_GUIDES if d.publish}
DRAFT = "australia-skilled-migration-demo"
CATALOG_URLS = (
    "/api/v1/catalog/countries/",
    "/api/v1/catalog/migration-types/",
    "/api/v1/catalog/categories/",
    "/api/v1/catalog/fields-of-study/",
    "/api/v1/catalog/education-levels/",
)


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def demo(db):
    demo_seed.seed_demo_guides()


def detail_url(slug):
    return reverse("guides:guide-detail", kwargs={"slug": slug})


def slugs_of(response):
    assert response.status_code == 200
    data = response.json()
    results = data["results"] if isinstance(data, dict) else data
    return {item["slug"] for item in results}


def test_catalog_endpoints_serve_seeded_reference_data(api, demo):
    for url in CATALOG_URLS:
        response = api.get(url)
        assert response.status_code == 200
        assert response.json(), url

    countries = {item["slug"] for item in api.get(CATALOG_URLS[0]).json()}
    assert "germany" in countries


def test_list_shows_only_published_guides(api, demo):
    slugs = slugs_of(api.get(LIST_URL))

    assert slugs == PUBLISHED
    assert DRAFT not in slugs


def test_filters_narrow_the_results(api, demo):
    assert slugs_of(api.get(LIST_URL, {"country": "germany"})) == {
        "germany-study-admission-demo",
        "germany-student-living-experience-demo",
    }
    assert slugs_of(api.get(LIST_URL, {"content_type": "experience"})) == {
        "germany-student-living-experience-demo"
    }
    assert slugs_of(api.get(LIST_URL, {"category": "visa"})) == {"canada-study-permit-demo"}
    # فقط راهنمای پیش‌نویس این نوع مهاجرت را دارد
    assert slugs_of(api.get(LIST_URL, {"migration_type": "skilled-migration"})) == set()


def test_search_is_persian_friendly(api, demo):
    germany = {
        "germany-study-admission-demo",
        "germany-student-living-experience-demo",
    }
    # «آلمان» و نسخه‌ی بدون مد (المان) هر دو پیدا می‌شوند
    assert slugs_of(api.get(LIST_URL, {"q": "آلمان"})) == germany
    assert slugs_of(api.get(LIST_URL, {"q": "المان"})) == germany
    # ک عربی در ورودی کاربر
    arabic_kaf = "\u0643\u0627\u0646\u0627\u062f\u0627"
    assert slugs_of(api.get(LIST_URL, {"q": arabic_kaf})) == {"canada-study-permit-demo"}
    # ورودی بی‌معنی خطا نمی‌دهد
    assert slugs_of(api.get(LIST_URL, {"q": "!!!"})) == set()


def test_detail_exposes_steps_sources_and_freshness(api, demo):
    guide_def = demo_seed.DEMO_GUIDES[0]

    response = api.get(detail_url(guide_def.slug))

    assert response.status_code == 200
    data = response.json()
    assert [s["title"] for s in data["steps"]] == [title for title, _ in guide_def.steps]
    assert data["sources"]
    assert data["last_verified_at"]


def test_draft_guide_is_not_reachable(api, demo):
    response = api.get(detail_url(DRAFT))

    assert response.status_code == 404
    assert "detail" in response.json()


def test_unpublished_guide_disappears_from_the_api(api, demo):
    slug = "canada-study-permit-demo"
    services.unpublish_guide(guide=Guide.objects.get(slug=slug))

    assert slug not in slugs_of(api.get(LIST_URL))
    assert api.get(detail_url(slug)).status_code == 404


def test_inactive_country_hides_its_guides(api, demo):
    Country.objects.filter(slug="germany").update(is_active=False)

    slugs = slugs_of(api.get(LIST_URL))

    assert slugs == {"canada-study-permit-demo"}
    assert api.get(detail_url("germany-study-admission-demo")).status_code == 404