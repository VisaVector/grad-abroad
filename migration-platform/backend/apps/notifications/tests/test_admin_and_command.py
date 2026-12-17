from io import StringIO

import pytest
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from apps.notifications.models import EmailStatus, OutboxEmail

pytestmark = pytest.mark.django_db


def make_email(**extra) -> OutboxEmail:
    data = {"to_email": "a@example.com", "subject": "موضوع", "body": "متن"}
    data.update(extra)
    return OutboxEmail.objects.create(**data)


def test_command_sends_pending_emails(mailoutbox):
    make_email()
    out = StringIO()

    call_command("send_pending_emails", stdout=out)

    assert len(mailoutbox) == 1
    assert "1 از 1" in out.getvalue()


def test_command_is_silent_when_queue_is_empty():
    out = StringIO()

    call_command("send_pending_emails", stdout=out)

    assert out.getvalue() == ""


def test_command_purges_old_sent_emails():
    old = make_email(
        status=EmailStatus.SENT, sent_at=timezone.now() - timezone.timedelta(days=40)
    )

    call_command("send_pending_emails", "--purge-days", "30", stdout=StringIO())

    assert not OutboxEmail.objects.filter(pk=old.pk).exists()


def test_admin_pages_render_and_hide_body(admin_client):
    email = make_email(body="SECRET-BODY")

    changelist = admin_client.get(reverse("admin:notifications_outboxemail_changelist"))
    detail = admin_client.get(reverse("admin:notifications_outboxemail_change", args=[email.pk]))

    assert changelist.status_code == 200
    assert detail.status_code == 200
    assert "SECRET-BODY" not in detail.content.decode()


def test_admin_requeue_action(admin_client):
    failed = make_email(status=EmailStatus.FAILED, attempts=5)

    admin_client.post(
        reverse("admin:notifications_outboxemail_changelist"),
        {"action": "requeue_failed_emails", "_selected_action": [failed.pk]},
        follow=True,
    )

    failed.refresh_from_db()
    assert failed.status == EmailStatus.PENDING
