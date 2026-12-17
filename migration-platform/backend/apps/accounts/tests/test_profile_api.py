import pytest
from django.urls import reverse

from apps.accounts.models import Role

pytestmark = pytest.mark.django_db

ME = reverse("accounts:me")


def test_me_requires_authentication(api):
    assert api.get(ME).status_code == 401
    assert api.patch(ME, {"city": "x"}, format="json").status_code == 401


def test_me_returns_account_and_default_profile(auth_client, user):
    response = auth_client.get(ME)

    assert response.status_code == 200
    body = response.json()
    assert body["email"] == user.email
    assert body["role"] == Role.APPLICANT
    assert body["is_email_verified"] is False
    assert body["profile"]["preferred_language"] == "fa"
    assert "password" not in body


def test_patch_updates_user_and_profile(auth_client):
    response = auth_client.patch(
        ME,
        {
            "first_name": "نیما",
            "city": "همدان",
            "phone_number": "۰۹۱۲۳۴۵۶۷۸۹",  # ارقام فارسی نرمال می‌شوند
            "preferred_language": "en",
        },
        format="json",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["first_name"] == "نیما"
    assert body["profile"]["city"] == "همدان"
    assert body["profile"]["phone_number"] == "09123456789"
    assert body["profile"]["preferred_language"] == "en"


def test_patch_is_partial(auth_client):
    auth_client.patch(ME, {"city": "همدان"}, format="json")

    response = auth_client.patch(ME, {"bio": "سلام"}, format="json")

    assert response.json()["profile"]["city"] == "همدان"
    assert response.json()["profile"]["bio"] == "سلام"


def test_patch_cannot_change_privileged_fields(auth_client, user):
    original_email = user.email

    response = auth_client.patch(
        ME,
        {"role": "admin", "email": "evil@example.com", "is_staff": True, "is_superuser": True},
        format="json",
    )

    assert response.status_code == 200
    user.refresh_from_db()
    assert user.role == Role.APPLICANT
    assert user.email == original_email
    assert not user.is_staff
    assert not user.is_superuser


@pytest.mark.parametrize(
    "payload",
    [{"phone_number": "abc"}, {"phone_number": "123"}, {"preferred_language": "de"}],
)
def test_patch_validates_input(auth_client, payload):
    assert auth_client.patch(ME, payload, format="json").status_code == 400


def test_blank_phone_number_is_allowed(auth_client):
    response = auth_client.patch(ME, {"phone_number": ""}, format="json")

    assert response.status_code == 200
