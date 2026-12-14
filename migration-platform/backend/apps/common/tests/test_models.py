from apps.common.models import PublishableModel


class Article(PublishableModel):
    class Meta:
        app_label = "common"
        managed = False


def test_new_publishable_is_draft():
    a = Article()
    assert a.status == PublishableModel.Status.DRAFT
    assert a.published_at is None
    assert not a.is_published


def test_mark_published_sets_status_and_keeps_first_date():
    a = Article()
    a._mark_published()
    first = a.published_at
    assert a.is_published
    assert first is not None
    a._mark_published()
    assert a.published_at == first
