import datetime

import pytest
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils import timezone

from apps.guides.models import Guide, GuideStep, Source

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------- Guide
def test_guide_defaults(make_guide):
    guide = make_guide()

    assert guide.status == Guide.Status.DRAFT
    assert guide.content_type == Guide.ContentType.OFFICIAL
    assert guide.published_at is None
    assert guide.last_verified_at is None
    assert not guide.is_published


def test_guide_slug_must_be_unique(make_guide):
    make_guide(slug="same")
    with pytest.raises(IntegrityError), transaction.atomic():
        make_guide(slug="same")


def test_published_guide_without_published_at_is_rejected(make_guide):
    with pytest.raises(IntegrityError), transaction.atomic():
        make_guide(status=Guide.Status.PUBLISHED, published_at=None)


def test_published_guide_with_published_at_is_accepted(make_guide):
    guide = make_guide(status=Guide.Status.PUBLISHED, published_at=timezone.now())

    assert guide.is_published


def test_draft_guide_without_published_at_is_accepted(make_guide):
    assert make_guide(status=Guide.Status.DRAFT, published_at=None).pk


def test_default_ordering_is_newest_published_first_and_drafts_last(make_guide):
    now = timezone.now()
    draft = make_guide()
    old = make_guide(status="published", published_at=now - datetime.timedelta(days=2))
    new = make_guide(status="published", published_at=now)

    assert list(Guide.objects.all()) == [new, old, draft]


def test_many_to_many_fields_may_be_empty_and_can_be_filled(
    make_guide, field_of_study, education_level
):
    guide = make_guide()
    assert guide.fields_of_study.count() == 0
    assert guide.education_levels.count() == 0

    guide.fields_of_study.add(field_of_study)
    guide.education_levels.add(education_level)

    assert list(field_of_study.guides.all()) == [guide]
    assert list(education_level.guides.all()) == [guide]


def test_deleting_country_with_guides_is_protected(make_guide, country):
    make_guide()
    with pytest.raises(ProtectedError):
        country.delete()


def test_deleting_category_or_migration_type_with_guides_is_protected(
    make_guide, category, migration_type
):
    make_guide()
    with pytest.raises(ProtectedError):
        category.delete()
    with pytest.raises(ProtectedError):
        migration_type.delete()


def test_deleting_guide_cascades_to_steps_and_sources(make_guide):
    guide = make_guide()
    GuideStep.objects.create(guide=guide, order=1, title="t", description="d")
    Source.objects.create(
        guide=guide, title="s", url="https://example.com", accessed_at=datetime.date.today()
    )

    guide.delete()

    assert GuideStep.objects.count() == 0
    assert Source.objects.count() == 0


# ------------------------------------------------------------ GuideStep
def test_steps_are_ordered_by_order(make_guide):
    guide = make_guide()
    GuideStep.objects.create(guide=guide, order=2, title="دوم", description="d")
    GuideStep.objects.create(guide=guide, order=1, title="اول", description="d")

    assert [s.title for s in guide.steps.all()] == ["اول", "دوم"]


def test_same_order_is_allowed_in_different_guides(make_guide):
    g1, g2 = make_guide(), make_guide()
    GuideStep.objects.create(guide=g1, order=1, title="a", description="d")
    GuideStep.objects.create(guide=g2, order=1, title="b", description="d")

    assert GuideStep.objects.filter(order=1).count() == 2


# این دو تست transaction=True می‌خواهند: constraint از نوع DEFERRED است و فقط در
# commit چک می‌شود. در تست عادی (که rollback می‌شود) هیچ‌وقت commit نداریم.
@pytest.mark.django_db(transaction=True)
def test_duplicate_order_in_same_guide_is_rejected_at_commit(make_guide):
    guide = make_guide()
    with pytest.raises(IntegrityError), transaction.atomic():
        GuideStep.objects.create(guide=guide, order=1, title="a", description="d")
        GuideStep.objects.create(guide=guide, order=1, title="b", description="d")


@pytest.mark.django_db(transaction=True)
def test_swapping_orders_inside_a_transaction_succeeds(make_guide):
    guide = make_guide()
    a = GuideStep.objects.create(guide=guide, order=1, title="a", description="d")
    b = GuideStep.objects.create(guide=guide, order=2, title="b", description="d")

    with transaction.atomic():
        a.order, b.order = b.order, a.order
        a.save()  # در این لحظه a و b هر دو order=2 دارند و نباید خطا بدهد
        b.save()

    assert [s.title for s in GuideStep.objects.filter(guide=guide)] == ["b", "a"]


# --------------------------------------------------------------- Source
def test_duplicate_source_url_in_same_guide_is_rejected(make_guide):
    guide = make_guide()
    today = datetime.date.today()
    Source.objects.create(guide=guide, title="a", url="https://x.org/p", accessed_at=today)
    with pytest.raises(IntegrityError), transaction.atomic():
        Source.objects.create(guide=guide, title="b", url="https://x.org/p", accessed_at=today)


def test_same_source_url_is_allowed_in_different_guides(make_guide):
    g1, g2 = make_guide(), make_guide()
    today = datetime.date.today()
    Source.objects.create(guide=g1, title="a", url="https://x.org/p", accessed_at=today)
    Source.objects.create(guide=g2, title="a", url="https://x.org/p", accessed_at=today)

    assert Source.objects.count() == 2


def test_sources_are_ordered_by_newest_access_date(make_guide):
    guide = make_guide()
    Source.objects.create(
        guide=guide, title="قدیمی", url="https://a.org", accessed_at=datetime.date(2024, 1, 1)
    )
    Source.objects.create(
        guide=guide, title="جدید", url="https://b.org", accessed_at=datetime.date(2025, 1, 1)
    )

    assert [s.title for s in guide.sources.all()] == ["جدید", "قدیمی"]