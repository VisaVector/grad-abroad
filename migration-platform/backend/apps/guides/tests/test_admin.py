import datetime

import pytest
from django.contrib.messages import get_messages
from django.urls import reverse
from django.utils import timezone

from apps.guides import services
from apps.guides.models import Guide, GuideStep


def changelist_url():
    return reverse("admin:guides_guide_changelist")


def change_url(guide):
    return reverse("admin:guides_guide_change", args=[guide.pk])


def form_data(guide, steps=(), **overrides):
    """داده POST فرم ادمین. steps = فهرست (step, order_جدید)."""
    data = {
        "title": guide.title,
        "slug": guide.slug,
        "summary": guide.summary,
        "body": guide.body,
        "content_type": guide.content_type,
        "country": guide.country_id,
        "category": guide.category_id,
        "migration_type": guide.migration_type_id,
        "steps-TOTAL_FORMS": str(len(steps)),
        "steps-INITIAL_FORMS": str(len(steps)),
        "steps-MIN_NUM_FORMS": "0",
        "steps-MAX_NUM_FORMS": "1000",
        "sources-TOTAL_FORMS": "0",
        "sources-INITIAL_FORMS": "0",
        "sources-MIN_NUM_FORMS": "0",
        "sources-MAX_NUM_FORMS": "1000",
        "_save": "Save",
    }
    for i, (step, order) in enumerate(steps):
        data.update(
            {
                f"steps-{i}-id": step.pk,
                f"steps-{i}-guide": guide.pk,
                f"steps-{i}-order": order,
                f"steps-{i}-title": step.title,
                f"steps-{i}-description": step.description,
            }
        )
    data.update(overrides)
    return data


def run_action(client, name, *guides):
    return client.post(
        changelist_url(),
        {"action": name, "_selected_action": [g.pk for g in guides]},
    )


def flash(response):
    return [str(m) for m in get_messages(response.wsgi_request)]


# ------------------------------------------------------------------ صفحات
@pytest.mark.django_db
def test_changelist_and_change_pages_render(admin_client, make_guide, make_step):
    guide = make_guide()
    make_step(guide)

    assert admin_client.get(changelist_url()).status_code == 200
    assert admin_client.get(change_url(guide)).status_code == 200
    assert admin_client.get(reverse("admin:guides_guide_add")).status_code == 200


# ----------------------------------------------------------------- Actionها
@pytest.mark.django_db
def test_publish_action_publishes_guide_with_source(admin_client, make_guide, make_source):
    guide = make_guide()
    make_source(guide)

    run_action(admin_client, "publish_selected", guide)

    guide.refresh_from_db()
    assert guide.is_published


@pytest.mark.django_db
def test_publish_action_reports_error_and_keeps_draft(admin_client, make_guide):
    guide = make_guide()

    response = run_action(admin_client, "publish_selected", guide)

    guide.refresh_from_db()
    assert guide.status == Guide.Status.DRAFT
    assert any(services.GuideHasNoSource.default_message in m for m in flash(response))


@pytest.mark.django_db
def test_publish_action_handles_mixed_selection(admin_client, make_guide, make_source):
    ok, bad = make_guide(), make_guide()
    make_source(ok)

    run_action(admin_client, "publish_selected", ok, bad)

    ok.refresh_from_db()
    bad.refresh_from_db()
    assert ok.is_published
    assert not bad.is_published


@pytest.mark.django_db
def test_unpublish_action(admin_client, make_guide, make_source):
    guide = make_guide()
    make_source(guide)
    services.publish_guide(guide=guide)

    run_action(admin_client, "unpublish_selected", guide)

    guide.refresh_from_db()
    assert guide.status == Guide.Status.DRAFT


@pytest.mark.django_db
def test_mark_verified_action(admin_client, make_guide):
    guide = make_guide()

    run_action(admin_client, "mark_verified_selected", guide)

    guide.refresh_from_db()
    assert guide.last_verified_at is not None


# --------------------------------------------------------- فیلد فقط‌خواندنی
@pytest.mark.django_db
def test_status_cannot_be_changed_through_the_form(admin_client, make_guide):
    guide = make_guide()

    response = admin_client.post(change_url(guide), form_data(guide, status="published"))

    assert response.status_code == 302
    guide.refresh_from_db()
    assert guide.status == Guide.Status.DRAFT


# --------------------------------------------------------- ترتیب مراحل (inline)
# transaction=True لازم است: constraint از نوع DEFERRED فقط در commit واقعی چک می‌شود.
@pytest.mark.django_db(transaction=True)
def test_swapping_step_orders_in_inline_succeeds(admin_client, make_guide, make_step):
    guide = make_guide()
    first = make_step(guide, title="اول", order=1)
    second = make_step(guide, title="دوم", order=2)

    response = admin_client.post(
        change_url(guide), form_data(guide, steps=[(first, 2), (second, 1)])
    )

    assert response.status_code == 302
    assert [s.title for s in GuideStep.objects.filter(guide=guide)] == ["دوم", "اول"]


@pytest.mark.django_db
def test_duplicate_orders_in_inline_are_rejected(admin_client, make_guide, make_step):
    guide = make_guide()
    first = make_step(guide, title="اول", order=1)
    second = make_step(guide, title="دوم", order=2)

    response = admin_client.post(
        change_url(guide), form_data(guide, steps=[(first, 1), (second, 1)])
    )

    assert response.status_code == 200  # فرم با خطا دوباره نمایش داده می‌شود
    assert [s.order for s in GuideStep.objects.filter(guide=guide)] == [1, 2]


# ------------------------------------------------------------------- فیلتر
@pytest.mark.django_db
def test_freshness_filter(admin_client, make_guide, make_published_guide):
    old = timezone.now() - datetime.timedelta(days=200)
    fresh = make_published_guide()
    stale = make_published_guide(last_verified_at=old)
    make_guide()  # پیش‌نویس

    def result_pks(value):
        response = admin_client.get(changelist_url(), {"freshness": value})
        return {g.pk for g in response.context["cl"].result_list}

    assert result_pks("stale") == {stale.pk}
    assert result_pks("fresh") == {fresh.pk}
