from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.notifications import services
from apps.notifications.models import EmailStatus, OutboxEmail

pytestmark = pytest.mark.django_db


def make_email(**extra) -> OutboxEmail:
    data = {"to_email": "a@example.com", "subject": "موضوع", "body": "متن"}
    data.update(extra)
    return OutboxEmail.objects.create(**data)


@pytest.fixture
def failing_smtp(monkeypatch):
    calls = []

    def boom(**kwargs):
        calls.append(kwargs)
        raise OSError("smtp down")

    monkeypatch.setattr("apps.notifications.services.send_mail", boom)
    return calls


def test_enqueue_sends_only_after_commit(django_capture_on_commit_callbacks, mailoutbox):
    with django_capture_on_commit_callbacks(execute=True):
        email = services.enqueue_email(to_email="a@example.com", subject="s", body="b")
        assert mailoutbox == []

    assert len(mailoutbox) == 1
    email.refresh_from_db()
    assert email.status == EmailStatus.SENT


def test_enqueue_respects_inline_setting(settings, django_capture_on_commit_callbacks, mailoutbox):
    settings.NOTIFICATIONS_SEND_INLINE = False

    with django_capture_on_commit_callbacks(execute=True):
        email = services.enqueue_email(to_email="a@example.com", subject="s", body="b")

    assert mailoutbox == []
    email.refresh_from_db()
    assert email.status == EmailStatus.PENDING


def test_enqueue_sanitizes_subject_and_validates_recipient():
    email = services.enqueue_email(to_email=" a@example.com ", subject="خط۱\nخط۲", body="b")

    assert email.subject == "خط۱ خط۲"
    assert email.to_email == "a@example.com"
    with pytest.raises(ValidationError):
        services.enqueue_email(to_email="not-an-email", subject="s", body="b")


def test_successful_delivery_marks_sent_and_clears_body(mailoutbox):
    email = make_email(body="secret-link")

    assert services.deliver_email(email_id=email.pk) is True

    email.refresh_from_db()
    assert email.status == EmailStatus.SENT
    assert email.sent_at is not None
    assert email.body == ""
    assert mailoutbox[0].body == "secret-link"


def test_delivery_is_not_repeated(mailoutbox):
    email = make_email()

    assert services.deliver_email(email_id=email.pk) is True
    assert services.deliver_email(email_id=email.pk) is False
    assert len(mailoutbox) == 1


def test_failure_schedules_retry_with_backoff(failing_smtp):
    email = make_email()

    assert services.deliver_email(email_id=email.pk) is False

    email.refresh_from_db()
    assert email.status == EmailStatus.PENDING
    assert email.attempts == 1
    assert "smtp down" in email.last_error
    assert email.next_attempt_at > timezone.now()
    assert email.body == "متن"


def test_email_fails_permanently_after_max_attempts(failing_smtp):
    email = make_email()

    for _ in range(services.MAX_ATTEMPTS):
        services.deliver_email(email_id=email.pk)

    email.refresh_from_db()
    assert email.status == EmailStatus.FAILED
    calls_before = len(failing_smtp)
    assert services.deliver_email(email_id=email.pk) is False
    assert len(failing_smtp) == calls_before


def test_send_pending_respects_next_attempt_time(mailoutbox):
    later = timezone.now() + timedelta(hours=1)
    make_email(next_attempt_at=later)

    assert services.send_pending().attempted == 0
    result = services.send_pending(now=later + timedelta(seconds=1))

    assert (result.attempted, result.sent) == (1, 1)
    assert len(mailoutbox) == 1


def test_send_pending_respects_limit(mailoutbox):
    for _ in range(3):
        make_email()

    result = services.send_pending(limit=2)

    assert (result.attempted, result.sent) == (2, 2)
    assert OutboxEmail.objects.filter(status=EmailStatus.PENDING).count() == 1


def test_requeue_failed_only_touches_failed():
    failed = make_email(status=EmailStatus.FAILED, attempts=5)
    pending = make_email(attempts=2)

    count = services.requeue_failed(queryset=OutboxEmail.objects.all())

    assert count == 1
    failed.refresh_from_db()
    pending.refresh_from_db()
    assert (failed.status, failed.attempts) == (EmailStatus.PENDING, 0)
    assert pending.attempts == 2


def test_purge_sent_removes_only_old_sent_emails():
    now = timezone.now()
    old = make_email(status=EmailStatus.SENT, sent_at=now - timedelta(days=40))
    recent = make_email(status=EmailStatus.SENT, sent_at=now - timedelta(days=1))
    pending = make_email()

    assert services.purge_sent(older_than_days=30) == 1

    assert not OutboxEmail.objects.filter(pk=old.pk).exists()
    assert OutboxEmail.objects.filter(pk__in=[recent.pk, pending.pk]).count() == 2
