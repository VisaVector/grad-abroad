import datetime

import pytest
from django.utils import timezone

from apps.guides import selectors
from apps.guides.models import Guide

pytestmark = pytest.mark.django_db


# ------------------------------------------------------ list_published_guides
def test_only_published_guides_are_listed(make_guide, make_published_guide):
    make_guide()
    published = make_published_guide()

    assert list(selectors.list_published_guides()) == [published]


def test_newest_published_first(make_published_guide):
    now = timezone.now()
    old = make_published_guide(published_at=now - datetime.timedelta(days=5))
    new = make_published_guide(published_at=now)

    assert list(selectors.list_published_guides()) == [new, old]


@pytest.mark.parametrize("fixture_name", ["country", "category", "migration_type"])
def test_guides_with_inactive_reference_are_hidden(request, make_published_guide, fixture_name):
    make_published_guide()
    ref = request.getfixturevalue(fixture_name)
    ref.is_active = False
    ref.save()

    assert list(selectors.list_published_guides()) == []


def test_list_does_not_cause_n_plus_one(make_published_guide, django_assert_num_queries):
    for _ in range(3):
        make_published_guide()

    with django_assert_num_queries(1):
        for guide in selectors.list_published_guides():
            _ = (guide.country.name, guide.category.name, guide.migration_type.name)


# -------------------------------------------------------- get_published_guide
def test_get_published_guide_returns_guide(make_published_guide):
    guide = make_published_guide(slug="x")

    assert selectors.get_published_guide("x") == guide


@pytest.mark.parametrize("case", ["draft", "unknown", "inactive_country"])
def test_get_published_guide_raises_does_not_exist(make_guide, make_published_guide, case):
    if case == "draft":
        make_guide(slug="x")
    elif case == "inactive_country":
        guide = make_published_guide(slug="x")
        guide.country.is_active = False
        guide.country.save()

    with pytest.raises(Guide.DoesNotExist):
        selectors.get_published_guide("x")


def test_get_published_guide_uses_constant_queries(
    make_published_guide,
    make_step,
    make_source,
    field_of_study,
    education_level,
    django_assert_max_num_queries,
):
    guide = make_published_guide(slug="x")
    guide.fields_of_study.add(field_of_study)
    guide.education_levels.add(education_level)
    make_step(guide)
    make_source(guide)

    with django_assert_max_num_queries(5):
        found = selectors.get_published_guide("x")
        list(found.steps.all())
        list(found.sources.all())
        list(found.fields_of_study.all())
        list(found.education_levels.all())


def test_inactive_fields_and_levels_are_not_returned(
    make_published_guide, field_of_study, education_level
):
    guide = make_published_guide(slug="x")
    guide.fields_of_study.add(field_of_study)
    guide.education_levels.add(education_level)
    field_of_study.is_active = False
    field_of_study.save()

    found = selectors.get_published_guide("x")

    assert list(found.fields_of_study.all()) == []
    assert list(found.education_levels.all()) == [education_level]


# ------------------------------------------------------------- search_guides
def slugs(qs):
    return [g.slug for g in qs]


def test_search_matches_title_summary_and_body(make_published_guide):
    make_published_guide(slug="t", title="ویزای دانشجویی")
    make_published_guide(slug="s", summary="درباره ویزای کار")
    make_published_guide(slug="b", body="شرایط ویزای اقامت")
    make_published_guide(slug="n", title="بدون ارتباط")

    assert set(slugs(selectors.search_guides("ویزا"))) == {"t", "s", "b"}


def test_search_ignores_drafts(make_guide, make_published_guide):
    make_guide(title="ویزای آلمان")
    published = make_published_guide(title="ویزای آلمان")

    assert list(selectors.search_guides("ویزا")) == [published]


@pytest.mark.parametrize(
    "query",
    [
        "\u0627\u0644\u0645\u0627\u0646",  # المان (بدون سر الف)
        "\u0622\u0644\u0645\u0627\u0646",  # آلمان
    ],
)
def test_search_normalizes_alef_madda(make_published_guide, query):
    make_published_guide(slug="g", title="تحصیل در \u0622\u0644\u0645\u0627\u0646")

    assert slugs(selectors.search_guides(query)) == ["g"]


def test_search_normalizes_arabic_yeh_and_kaf(make_published_guide):
    make_published_guide(slug="g", title="\u06a9\u0627\u0631 \u062a\u062d\u0635\u06cc\u0644\u06cc")

    # ك و ي عربی در ورودی کاربر
    query = "\u0643\u0627\u0631 \u062a\u062d\u0635\u064a\u0644\u064a"
    assert slugs(selectors.search_guides(query)) == ["g"]


def test_search_normalizes_digits(make_published_guide):
    make_published_guide(slug="g", body="آخرین به‌روزرسانی 2025")

    assert slugs(selectors.search_guides("\u06f2\u06f0\u06f2\u06f5")) == ["g"]


def test_search_normalizes_zwnj(make_published_guide):
    make_published_guide(slug="g", body="می\u200cخواهم مهاجرت کنم")

    assert slugs(selectors.search_guides("می خواهم")) == ["g"]


def test_search_supports_prefix_matching(make_published_guide):
    make_published_guide(slug="g", title="تحصیل در آلمان")

    assert slugs(selectors.search_guides("تحص")) == ["g"]


def test_search_requires_all_terms(make_published_guide):
    make_published_guide(slug="both", title="تحصیل ارشد در آلمان")
    make_published_guide(slug="one", title="تحصیل در کانادا")

    assert slugs(selectors.search_guides("تحصیل آلمان")) == ["both"]


def test_search_orders_by_relevance(make_published_guide):
    make_published_guide(slug="low", body="اطلاعات ویزا")
    make_published_guide(slug="high", title="ویزا کار", body="ویزا کار و ویزا")

    assert slugs(selectors.search_guides("ویزا")) == ["high", "low"]


@pytest.mark.parametrize("garbage", ["", "   ", "'&|!:()<>", None])
def test_search_with_no_usable_terms_returns_nothing_and_never_crashes(
    make_published_guide, garbage
):
    make_published_guide()

    assert list(selectors.search_guides(garbage)) == []


def test_search_works_on_a_given_queryset(make_published_guide, other_country):
    germany = make_published_guide(slug="de", title="ویزا")
    make_published_guide(slug="ca", title="ویزا", country=other_country)
    only_germany = selectors.list_published_guides().filter(country=germany.country)

    assert slugs(selectors.search_guides("ویزا", queryset=only_germany)) == ["de"]
