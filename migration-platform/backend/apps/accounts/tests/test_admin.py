import pytest
from django.urls import reverse

from apps.accounts.models import Role

pytestmark = pytest.mark.django_db

CHANGELIST = "admin:accounts_user_changelist"


def test_admin_pages_render(admin_client, user):
    assert admin_client.get(reverse(CHANGELIST)).status_code == 200
    assert admin_client.get(reverse("admin:accounts_user_add")).status_code == 200
    change = reverse("admin:accounts_user_change", args=[user.pk])
    assert admin_client.get(change).status_code == 200


def test_role_action_changes_roles(admin_client, user):
    response = admin_client.post(
        reverse(CHANGELIST),
        {"action": "set_role_advisor", "_selected_action": [user.pk]},
        follow=True,
    )

    assert response.status_code == 200
    user.refresh_from_db()
    assert user.role == Role.ADVISOR


def test_role_action_refuses_to_demote_superuser(admin_client, admin_user):
    response = admin_client.post(
        reverse(CHANGELIST),
        {"action": "set_role_applicant", "_selected_action": [admin_user.pk]},
        follow=True,
    )

    admin_user.refresh_from_db()
    assert admin_user.role == Role.ADMIN
    assert "نقش ابرکاربر قابل تغییر نیست" in response.content.decode()
