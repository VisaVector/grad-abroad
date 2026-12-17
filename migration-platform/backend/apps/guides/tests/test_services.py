import datetime

import pytest
from django.db import connection
from django.utils import timezone

from apps.guides import services
from apps.guides.models import Guide

pytestmark = pytest.mark.django_db


# ------------------------------------------------------------ publish_guide
def test_publish_requires_at_least_one_source(make_guide):
    guide = make_guide()

    with pytest.raises(services.GuideHasNoSource) as exc:
        services.publish_guide(guide=guide)

    assert exc.value.code == "guide_has_no_source"
    assert exc.value.status_code == 400
    guide.refresh_from_db()
    assert guide.status == Guide.Status.DRAFT
    assert guide.published_at is None
    assert guide.last_verified_at is None


def test_publish_with_source_sets_status_and_dates(make_guide, make_source):
    guide = make_guide()
    make_source(guide)
    before = timezone.now()

    result = services.publish_guide(guide=guide)

    assert result is guide
    guide.refresh_from_db()
    assert guide.is_published
    assert before <= guide.published_at <= timezone.now()
    assert before <= guide.last_verified_at <= timezone.now()


def test_publish_sources_of_other_guides_do_not_count(make_guide, make_source):
    guide, other = make_guide(), make_guide()
    make_source(other)

    with pytest.raises(services.GuideHasNoSource):
        services.publish_guide(guide=guide)


def test_publish_already_published_raises_conflict(make_guide, make_source):
    guide = make_guide()
    make_source(guide)
    services.publish_guide(guide=guide)
    first_date = guide.published_at

    with pytest.raises(services.GuideAlreadyPublished) as exc:
        services.publish_guide(guide=guide)

    assert exc.value.status_code == 409
    assert exc.value.code == "guide_already_published"
    guide.refresh_from_db()
    assert guide.published_at == first_date


def test_publish_uses_database_state_not_stale_instance(make_guide, make_source):
    guide = make_guide()
    make_source(guide)
    stale_copy = Guide.objects.get(pk=guide.pk)
    services.publish_guide(guide=guide)

    with pytest.raises(services.GuideAlreadyPublished):
        services.publish_guide(guide=stale_copy)


# ----------------------------------------------------------- unpublish_guide
def test_unpublish_returns_to_draft_and_keeps_first_publication_date(make_guide, make_source):
    guide = make_guide()
    make_source(guide)
    services.publish_guide(guide=guide)
    first_date = guide.published_at

    services.unpublish_guide(guide=guide)

    guide.refresh_from_db()
    assert guide.status == Guide.Status.DRAFT
    assert guide.published_at == first_date


def test_republish_keeps_original_published_at(make_guide, make_source):
    guide = make_guide()
    make_source(guide)
    services.publish_guide(guide=guide)
    first_date = guide.published_at
    services.unpublish_guide(guide=guide)

    services.publish_guide(guide=guide)

    guide.refresh_from_db()
    assert guide.is_published
    assert guide.published_at == first_date


def test_unpublish_draft_raises_conflict(make_guide):
    guide = make_guide()

    with pytest.raises(services.GuideNotPublished) as exc:
        services.unpublish_guide(guide=guide)

    assert exc.value.status_code == 409
    assert exc.value.code == "guide_not_published"


# ------------------------------------------------------------- mark_verified
def test_mark_verified_defaults_to_now(make_guide):
    guide = make_guide()
    before = timezone.now()

    services.mark_verified(guide=guide)

    guide.refresh_from_db()
    assert before <= guide.last_verified_at <= timezone.now()


def test_mark_verified_accepts_explicit_datetime(make_guide):
    guide = make_guide()
    moment = datetime.datetime(2025, 1, 20, 6, 30, tzinfo=datetime.UTC)

    services.mark_verified(guide=guide, at=moment)

    guide.refresh_from_db()
    assert guide.last_verified_at == moment


def test_mark_verified_works_for_drafts_and_touches_updated_at(make_guide):
    guide = make_guide()
    before = guide.updated_at

    services.mark_verified(guide=guide)

    guide.refresh_from_db()
    assert guide.status == Guide.Status.DRAFT
    assert guide.updated_at > before


# ------------------------------------------------------------- reorder_steps
def titles(guide):
    return [s.title for s in guide.steps.all()]


def test_reorder_steps_applies_new_order(make_guide, make_step):
    guide = make_guide()
    a = make_step(guide, title="a")
    b = make_step(guide, title="b")
    c = make_step(guide, title="c")

    result = services.reorder_steps(guide=guide, ordered_step_ids=[c.pk, a.pk, b.pk])

    assert [s.title for s in result] == ["c", "a", "b"]
    assert titles(guide) == ["c", "a", "b"]
    assert [s.order for s in guide.steps.all()] == [1, 2, 3]
    connection.check_constraints()  # constraint از نوع DEFERRED است؛ وضعیت نهایی باید معتبر باشد


def test_reorder_steps_swap_two_steps(make_guide, make_step):
    guide = make_guide()
    a = make_step(guide, title="a")
    b = make_step(guide, title="b")

    services.reorder_steps(guide=guide, ordered_step_ids=[b.pk, a.pk])

    assert titles(guide) == ["b", "a"]
    connection.check_constraints()


def test_reorder_steps_normalizes_gaps(make_guide, make_step):
    guide = make_guide()
    a = make_step(guide, title="a", order=10)
    b = make_step(guide, title="b", order=20)
    c = make_step(guide, title="c", order=30)

    services.reorder_steps(guide=guide, ordered_step_ids=[a.pk, b.pk, c.pk])

    assert [s.order for s in guide.steps.all()] == [1, 2, 3]
    assert titles(guide) == ["a", "b", "c"]


def test_reorder_steps_does_not_touch_other_guides(make_guide, make_step):
    guide, other = make_guide(), make_guide()
    a = make_step(guide, title="a")
    b = make_step(guide, title="b")
    other_step = make_step(other, title="x", order=7)

    services.reorder_steps(guide=guide, ordered_step_ids=[b.pk, a.pk])

    other_step.refresh_from_db()
    assert other_step.order == 7


@pytest.mark.parametrize("case", ["missing", "extra", "duplicate", "foreign", "empty"])
def test_reorder_steps_rejects_invalid_lists_and_changes_nothing(make_guide, make_step, case):
    guide, other = make_guide(), make_guide()
    a = make_step(guide, title="a")
    b = make_step(guide, title="b")
    foreign = make_step(other, title="f")
    ids = {
        "missing": [b.pk],
        "extra": [b.pk, a.pk, 999_999],
        "duplicate": [a.pk, a.pk, b.pk],
        "foreign": [b.pk, foreign.pk],
        "empty": [],
    }[case]

    with pytest.raises(services.InvalidStepOrder) as exc:
        services.reorder_steps(guide=guide, ordered_step_ids=ids)

    assert exc.value.code == "invalid_step_order"
    assert titles(guide) == ["a", "b"]


def test_reorder_steps_on_guide_without_steps_is_noop(make_guide):
    assert services.reorder_steps(guide=make_guide(), ordered_step_ids=[]) == []
