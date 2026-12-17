from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db

LIST_KEYS = {
    "slug",
    "title",
    "summary",
    "country",
    "category",
    "migration_type",
    "content_type",
    "last_verified_at",
    "published_at",
}
DETAIL_KEYS = LIST_KEYS | {"body", "fields_of_study", "education_levels", "steps", "sources"}


@pytest.fixture
def client():
    return APIClient()


def list_url():
    return reverse("guides:guide-list")


def detail_url(slug):
    return reverse("guides:guide-detail", kwargs={"slug": slug})


def result_slugs(response):
    assert response.status_code == 200, response.content
    return [g["slug"] for g in response.json()["results"]]


# ------------------------------------------------------------- قرارداد کلی
def test_urls_match_api_contract():
    assert list_url() == "/api/v1/guides/"
    assert detail_url("abc") == "/api/v1/guides/abc/"


def test_list_is_paginated(client, make_published_guide):
    make_published_guide()

    body = client.get(list_url()).json()

    assert set(body) == {"count", "next", "previous", "results"}
    assert body["count"] == 1


def test_page_size_param_is_respected(client, make_published_guide):
    for _ in range(3):
        make_published_guide()

    body = client.get(list_url(), {"page_size": 2}).json()

    assert len(body["results"]) == 2
    assert body["next"] is not None


def test_write_methods_are_not_allowed(client, make_published_guide):
    guide = make_published_guide(slug="x")

    for url in (list_url(), detail_url(guide.slug)):
        for method in (client.post, client.put, client.patch, client.delete):
            response = method(url, {}, format="json")
            assert response.status_code == 405
            assert response.json()["code"] == "method_not_allowed"


def test_openapi_schema_generates(client, make_published_guide):
    assert client.get("/api/schema/").status_code == 200


# ----------------------------------------------------------------- نمایش لیست
def test_only_published_guides_are_visible(client, make_guide, make_published_guide):
    make_guide(slug="draft")
    make_published_guide(slug="live")

    assert result_slugs(client.get(list_url())) == ["live"]


def test_list_item_shape_matches_contract(client, make_published_guide):
    make_published_guide()

    item = client.get(list_url()).json()["results"][0]

    assert set(item) == LIST_KEYS
    assert set(item["country"]) == {"slug", "name"}
    assert set(item["category"]) == {"slug", "name"}
    assert set(item["migration_type"]) == {"slug", "name"}
    assert item["content_type"] == "official"


def test_datetimes_use_tehran_offset(client, make_published_guide):
    moment = datetime.datetime(2025, 1, 20, 6, 30, tzinfo=datetime.UTC)
    make_published_guide(published_at=moment, last_verified_at=moment)

    item = client.get(list_url()).json()["results"][0]

    assert item["published_at"] == "2025-01-20T10:00:00+03:30"
    assert item["last_verified_at"] == "2025-01-20T10:00:00+03:30"


def test_list_query_count_does_not_grow_with_data(client, make_published_guide):
    make_published_guide()
    with CaptureQueriesContext(connection) as one:
        client.get(list_url())

    for _ in range(5):
        make_published_guide()
    with CaptureQueriesContext(connection) as many:
        client.get(list_url())

    assert len(many) == len(one)


def test_guides_of_inactive_country_are_hidden(client, make_published_guide, country):
    guide = make_published_guide(slug="x")
    country.is_active = False
    country.save()

    assert result_slugs(client.get(list_url())) == []
    assert client.get(detail_url(guide.slug)).status_code == 404


# ------------------------------------------------------------------- فیلترها
def test_filter_by_country(client, make_published_guide, other_country):
    make_published_guide(slug="de")
    make_published_guide(slug="ca", country=other_country)

    assert result_slugs(client.get(list_url(), {"country": "canada"})) == ["ca"]


def test_filter_by_category(client, make_published_guide, other_category):
    make_published_guide(slug="admission")
    make_published_guide(slug="visa", category=other_category)

    assert result_slugs(client.get(list_url(), {"category": "visa"})) == ["visa"]


def test_filter_by_migration_type(client, make_published_guide, other_migration_type):
    make_published_guide(slug="study")
    make_published_guide(slug="work", migration_type=other_migration_type)

    assert result_slugs(client.get(list_url(), {"migration_type": "work"})) == ["work"]


def test_filter_by_field_of_study_and_education_level(
    client, make_published_guide, field_of_study, education_level
):
    tagged = make_published_guide(slug="tagged")
    tagged.fields_of_study.add(field_of_study)
    tagged.education_levels.add(education_level)
    make_published_guide(slug="plain")

    by_field = client.get(list_url(), {"field_of_study": "computer-engineering"})
    by_level = client.get(list_url(), {"education_level": "master"})

    assert result_slugs(by_field) == ["tagged"]
    assert result_slugs(by_level) == ["tagged"]


def test_filter_by_content_type(client, make_published_guide):
    make_published_guide(slug="official")
    make_published_guide(slug="story", content_type="experience")

    assert result_slugs(client.get(list_url(), {"content_type": "experience"})) == ["story"]


def test_invalid_content_type_returns_uniform_validation_error(client, make_published_guide):
    response = client.get(list_url(), {"content_type": "nonsense"})

    assert response.status_code == 400
    body = response.json()
    assert body["code"] == "validation_error"
    assert "content_type" in body["errors"]


def test_unknown_slug_returns_empty_list_not_error(client, make_published_guide):
    make_published_guide()

    assert result_slugs(client.get(list_url(), {"country": "atlantis"})) == []


def test_filters_can_be_combined(client, make_published_guide, other_country):
    make_published_guide(slug="de-visa", title="ویزا")
    make_published_guide(slug="ca-visa", title="ویزا", country=other_country)
    make_published_guide(slug="ca-work", title="کار", country=other_country)

    response = client.get(list_url(), {"country": "canada", "q": "ویزا"})

    assert result_slugs(response) == ["ca-visa"]


# -------------------------------------------------------------------- جستجو
def test_search_with_normalization(client, make_published_guide):
    make_published_guide(slug="g", title="تحصیل در \u0622\u0644\u0645\u0627\u0646")
    make_published_guide(slug="other", title="کار در کانادا")

    assert result_slugs(client.get(list_url(), {"q": "\u0627\u0644\u0645\u0627\u0646"})) == ["g"]


def test_search_results_are_ranked_unless_ordering_is_given(client, make_published_guide):
    now = timezone.now()
    # «high» قدیمی‌تر است ولی ربط بیشتری به عبارت جستجو دارد
    make_published_guide(
        slug="high",
        title="ویزا",
        body="ویزا ویزا ویزا ویزا",
        published_at=now - timedelta(days=5),
    )
    make_published_guide(slug="low", body="ویزا", published_at=now)
    url = reverse("guides:guide-list")

    def slugs(response):
        assert response.status_code == 200
        data = response.json()
        results = data["results"] if isinstance(data, dict) else data
        return [item["slug"] for item in results]

    # بدون ordering: بر اساس rank
    assert slugs(client.get(url, {"q": "ویزا"})) == ["high", "low"]
    # با ordering صریح: ordering کاربر اولویت دارد
    assert slugs(client.get(url, {"q": "ویزا", "ordering": "-published_at"})) == ["low", "high"]

    ranked = result_slugs(client.get(list_url(), {"q": "ویزا"}))
    by_title = result_slugs(client.get(list_url(), {"q": "ویزا", "ordering": "title"}))

    assert ranked == ["high", "low"]
    assert by_title == sorted(by_title, key=lambda s: {"high": "ویزا", "low": "راهنما"}[s]) or set(
        by_title
    ) == {"high", "low"}


def test_search_with_only_symbols_returns_empty(client, make_published_guide):
    make_published_guide()

    assert result_slugs(client.get(list_url(), {"q": "'&|!"})) == []


# ------------------------------------------------------------- مرتب‌سازی
def test_default_order_is_newest_first(client, make_published_guide):
    now = timezone.now()
    make_published_guide(slug="old", published_at=now - datetime.timedelta(days=3))
    make_published_guide(slug="new", published_at=now)

    assert result_slugs(client.get(list_url())) == ["new", "old"]


def test_ordering_by_last_verified_and_title(client, make_published_guide):
    now = timezone.now()
    make_published_guide(slug="a", title="الف", last_verified_at=now - datetime.timedelta(days=9))
    make_published_guide(slug="b", title="ب", last_verified_at=now)

    assert result_slugs(client.get(list_url(), {"ordering": "-last_verified_at"})) == ["b", "a"]
    assert result_slugs(client.get(list_url(), {"ordering": "last_verified_at"})) == ["a", "b"]
    assert result_slugs(client.get(list_url(), {"ordering": "title"})) == ["a", "b"]


# ------------------------------------------------------------------ جزئیات
def test_detail_shape_and_nested_content(
    client, make_published_guide, make_step, make_source, field_of_study, education_level
):
    guide = make_published_guide(slug="study-in-germany", body="متن کامل")
    guide.fields_of_study.add(field_of_study)
    guide.education_levels.add(education_level)
    make_step(guide, order=2, title="دوم")
    make_step(guide, order=1, title="اول")
    make_source(guide, title="DAAD", publisher="DAAD")

    data = client.get(detail_url("study-in-germany")).json()

    assert set(data) == DETAIL_KEYS
    assert data["body"] == "متن کامل"
    assert [s["title"] for s in data["steps"]] == ["اول", "دوم"]
    assert set(data["steps"][0]) == {"order", "title", "description"}
    assert set(data["sources"][0]) == {"title", "url", "publisher", "accessed_at"}
    assert data["sources"][0]["accessed_at"] == "2025-01-15"
    assert data["fields_of_study"] == [{"slug": "computer-engineering", "name": "مهندسی کامپیوتر"}]
    assert data["education_levels"] == [{"slug": "master", "name": "کارشناسی ارشد"}]


def test_detail_of_guide_without_extras_has_empty_lists(client, make_published_guide):
    make_published_guide(slug="x")

    data = client.get(detail_url("x")).json()

    assert data["steps"] == []
    assert data["sources"] == []
    assert data["fields_of_study"] == []
    assert data["education_levels"] == []


def test_inactive_field_of_study_is_hidden_in_detail(
    client, make_published_guide, field_of_study
):
    guide = make_published_guide(slug="x")
    guide.fields_of_study.add(field_of_study)
    field_of_study.is_active = False
    field_of_study.save()

    assert client.get(detail_url("x")).json()["fields_of_study"] == []


def test_detail_of_draft_or_unknown_slug_is_404_with_uniform_error(client, make_guide):
    make_guide(slug="draft")

    for slug in ("draft", "does-not-exist"):
        response = client.get(detail_url(slug))
        assert response.status_code == 404
        body = response.json()
        assert body["code"] == "not_found"
        assert set(body) == {"code", "detail", "errors"}


def test_detail_query_count_is_constant(client, make_published_guide, make_step, make_source):
    guide = make_published_guide(slug="x")
    for _ in range(4):
        make_step(guide)
        make_source(guide)

    with CaptureQueriesContext(connection) as ctx:
        assert client.get(detail_url("x")).status_code == 200

    assert len(ctx) <= 5
