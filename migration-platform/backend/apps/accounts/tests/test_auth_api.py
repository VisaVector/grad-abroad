import pytest
from django.urls import reverse
from rest_framework.throttling import ScopedRateThrottle

from apps.accounts.models import User

pytestmark = pytest.mark.django_db

REGISTER = reverse("accounts:register")
LOGIN = reverse("accounts:login")
REFRESH = reverse("accounts:token-refresh")
LOGOUT = reverse("accounts:logout")
CHANGE_PASSWORD = reverse("accounts:password-change")
NEW_PASSWORD = "An0ther-Strong-Pass!"


def register(api, **overrides):
    payload = {
        "email": "New.User@Example.com",
        "password": "S3cure-pass-Phrase!",
        "first_name": "نیما",
    }
    payload.update(overrides)
    return api.post(REGISTER, payload, format="json")


def login(api, email, password):
    return api.post(LOGIN, {"email": email, "password": password}, format="json")


# ---------- ثبت‌نام ----------


def test_register_creates_user(api):
    response = register(api)

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new.user@example.com"
    assert "password" not in body
    user = User.objects.get(email="new.user@example.com")
    assert user.check_password("S3cure-pass-Phrase!")
    assert user.is_active
    assert not user.is_staff
    assert user.email_verified_at is None


def test_register_rejects_duplicate_email_case_insensitively(api, user):
    response = register(api, email=user.email.upper())

    assert response.status_code == 409
    assert response.json()["code"] == "email_already_registered"


def test_register_rejects_weak_password(api):
    response = register(api, password="12345678")

    assert response.status_code == 400
    assert User.objects.count() == 0


def test_register_rejects_invalid_email(api):
    assert register(api, email="not-an-email").status_code == 400


def test_register_ignores_privileged_fields(api):
    response = register(api, is_staff=True, is_superuser=True)

    assert response.status_code == 201
    user = User.objects.get(email="new.user@example.com")
    assert not user.is_staff
    assert not user.is_superuser


# ---------- ورود ----------


def test_login_returns_token_pair(api, user, password):
    response = login(api, user.email, password)

    assert response.status_code == 200
    assert {"access", "refresh"} <= set(response.json())


def test_login_is_case_insensitive_and_updates_last_login(api, user, password):
    assert user.last_login is None

    response = login(api, user.email.upper(), password)

    assert response.status_code == 200
    user.refresh_from_db()
    assert user.last_login is not None


@pytest.mark.parametrize("email, pwd", [("nobody@example.com", "x"), (None, "wrong")])
def test_login_rejects_bad_credentials(api, user, email, pwd):
    response = login(api, email or user.email, pwd)

    assert response.status_code == 401


def test_login_rejects_inactive_user(api, make_user, password):
    inactive = make_user(is_active=False)

    assert login(api, inactive.email, password).status_code == 401


def test_access_token_authenticates_requests(api, user, password):
    access = login(api, user.email, password).json()["access"]
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    response = api.post(
        CHANGE_PASSWORD,
        {"old_password": password, "new_password": NEW_PASSWORD},
        format="json",
    )

    assert response.status_code == 204


def test_login_is_throttled(api, monkeypatch):
    monkeypatch.setitem(ScopedRateThrottle.THROTTLE_RATES, "auth_login", "2/min")
    payload = {"email": "nobody@example.com", "password": "x"}

    assert api.post(LOGIN, payload, format="json").status_code == 401
    assert api.post(LOGIN, payload, format="json").status_code == 401
    assert api.post(LOGIN, payload, format="json").status_code == 429


# ---------- refresh / logout ----------


def test_refresh_rotates_and_blacklists_old_token(api, user, password):
    tokens = login(api, user.email, password).json()

    first = api.post(REFRESH, {"refresh": tokens["refresh"]}, format="json")
    reuse = api.post(REFRESH, {"refresh": tokens["refresh"]}, format="json")

    assert first.status_code == 200
    assert first.json()["refresh"] != tokens["refresh"]
    assert reuse.status_code == 401


def test_logout_blacklists_refresh_token(api, user, password):
    tokens = login(api, user.email, password).json()

    response = api.post(LOGOUT, {"refresh": tokens["refresh"]}, format="json")

    assert response.status_code == 204
    assert api.post(REFRESH, {"refresh": tokens["refresh"]}, format="json").status_code == 401


def test_logout_is_idempotent_and_tolerates_garbage(api, user, password):
    tokens = login(api, user.email, password).json()

    assert api.post(LOGOUT, {"refresh": tokens["refresh"]}, format="json").status_code == 204
    assert api.post(LOGOUT, {"refresh": tokens["refresh"]}, format="json").status_code == 204
    assert api.post(LOGOUT, {"refresh": "garbage"}, format="json").status_code == 204


def test_logout_requires_refresh_field(api):
    assert api.post(LOGOUT, {}, format="json").status_code == 400


# ---------- تغییر رمز ----------


def test_change_password_requires_authentication(api):
    response = api.post(CHANGE_PASSWORD, {"old_password": "a", "new_password": "b"}, format="json")

    assert response.status_code == 401


def test_change_password_rejects_wrong_old_password(auth_client):
    response = auth_client.post(
        CHANGE_PASSWORD,
        {"old_password": "wrong", "new_password": NEW_PASSWORD},
        format="json",
    )

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_old_password"


def test_change_password_rejects_weak_new_password(auth_client, user, password):
    response = auth_client.post(
        CHANGE_PASSWORD,
        {"old_password": password, "new_password": "12345678"},
        format="json",
    )

    assert response.status_code == 400
    user.refresh_from_db()
    assert user.check_password(password)


def test_change_password_revokes_existing_sessions(api, user, password):
    tokens = login(api, user.email, password).json()
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

    response = api.post(
        CHANGE_PASSWORD,
        {"old_password": password, "new_password": NEW_PASSWORD},
        format="json",
    )
    api.credentials()

    assert response.status_code == 204
    user.refresh_from_db()
    assert user.check_password(NEW_PASSWORD)
    assert api.post(REFRESH, {"refresh": tokens["refresh"]}, format="json").status_code == 401
    assert login(api, user.email, NEW_PASSWORD).status_code == 200
