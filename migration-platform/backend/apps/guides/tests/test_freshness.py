import datetime

import pytest
from django.utils import timezone

from apps.guides import freshness
from apps.guides.models import Guide

pytestmark = pytest.mark.django_db


def days_ago(n):
    return timezone.now() - datetime.timedelta(days=n)


@pytest.fixture
def guides(make_guide, make_published_guide):
    return {
        "fresh": make_published_guide(last_verified_at=days_ago(10)),
        "old": make_published_guide(last_verified_at=days_ago(200)),
        "never": make_published_guide(last_verified_at=None),
        "draft": make_guide(),
    }


def pks(q):
    return set(Guide.objects.filter(q).values_list("pk", flat=True))


def test_needs_review_contains_old_and_never_verified_published_only(guides):
    assert pks(freshness.needs_review_q()) == {guides["old"].pk, guides["never"].pk}


def test_up_to_date_contains_only_recently_verified_published(guides):
    assert pks(freshness.up_to_date_q()) == {guides["fresh"].pk}


def test_drafts_are_in_neither_set(guides):
    assert guides["draft"].pk not in pks(freshness.needs_review_q())
    assert guides["draft"].pk not in pks(freshness.up_to_date_q())


def test_now_parameter_makes_cutoff_deterministic(make_published_guide):
    guide = make_published_guide(last_verified_at=days_ago(10))
    future = timezone.now() + datetime.timedelta(days=400)

    assert guide.pk in pks(freshness.needs_review_q(now=future))
    assert guide.pk not in pks(freshness.up_to_date_q(now=future))


def test_threshold_is_configurable(settings, make_published_guide):
    guide = make_published_guide(last_verified_at=days_ago(10))
    settings.GUIDES_STALE_AFTER_DAYS = 5

    assert guide.pk in pks(freshness.needs_review_q())
