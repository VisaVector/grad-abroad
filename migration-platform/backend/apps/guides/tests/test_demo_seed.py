from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.guides import demo_seed
from apps.guides.models import Guide

pytestmark = pytest.mark.django_db


def test_command_refuses_outside_debug_without_force(settings):
    settings.DEBUG = False

    with pytest.raises(CommandError):
        call_command("seed_demo_guides", stdout=StringIO())

    assert Guide.objects.count() == 0


def test_command_with_force_creates_guides(settings):
    settings.DEBUG = False

    call_command("seed_demo_guides", "--force", stdout=StringIO())

    assert Guide.objects.count() == len(demo_seed.DEMO_GUIDES)


def test_demo_seed_is_idempotent():
    first = demo_seed.seed_demo_guides()
    second = demo_seed.seed_demo_guides()

    assert len(first) == len(demo_seed.DEMO_GUIDES)
    assert second == []
    assert Guide.objects.count() == len(demo_seed.DEMO_GUIDES)


def test_published_demo_guides_have_source_and_verification_date():
    demo_seed.seed_demo_guides()

    published = Guide.objects.filter(published_at__isnull=False)
    expected = sum(1 for demo in demo_seed.DEMO_GUIDES if demo.publish)
    assert published.count() == expected
    for guide in published:
        assert guide.sources.exists()
        assert guide.last_verified_at is not None


def test_unpublished_demo_guide_stays_draft():
    demo_seed.seed_demo_guides()

    drafts = Guide.objects.filter(published_at__isnull=True)
    assert [g.slug for g in drafts] == ["australia-skilled-migration-demo"]