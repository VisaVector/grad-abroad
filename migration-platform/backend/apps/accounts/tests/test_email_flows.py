import re
from urllib.parse import parse_qs, urlparse

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.throttling import ScopedRateThrottle

from apps.accounts import tokens
from apps.accounts.models import User
from apps.notifications.models import EmailStatus, OutboxEmail

pytestmark = pytest.mark.django_db

REGISTER = reverse("accounts:register")
LOGIN = reverse("accounts:login")
REFRESH = reverse("accounts:token-refresh")
VERIFY = reverse("accounts:email-verify")
RESEND = reverse("accounts:email-resend")
RESET = reverse("accounts:password-reset")
RESET_CONFIRM = reverse("accounts:password-reset-confirm")
NEW_PASSWORD = "Brand-New-Passw0rd!"


def link_params(message) -> dict[str, str]:
    link = re.search(r"https?://\S+", message.body).group(0)
    return {key: values[0] for key, values in parse_qs(urlparse(link).query).items()}


# ---------- تأیید ایمیل ----------


def test_registration_sends_verification_email_and_link_verifies(
    api, mailoutbox, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        response = api.post(
            REGISTER,
            {"email": "new@example.com", "password": "S3cure-pass-Phrase!"},
            format="json",
        )

    assert response.status_code == 201
    assert len(mailoutbox) == 1
    assert mailoutbox[0].to == ["new@example.com"]

    verify = api.post(VERIFY, {"token": link_params(mailoutbox[0])["token"]}, format="json")

    assert verify.status_code == 204
    assert User.objects.get(email="new@example.com").is_email_verified


def test_registration_succeeds_even_if_email_delivery_fails(
    api, monkeypatch, django_capture_on_commit_callbacks
):
    def boom(**kwargs):
        raise OSError("smtp down")

    monkeypatch.setattr("apps.notifications.services.send_mail", boom)

    with django_capture_on_commit_callbacks(execute=True):
        response = api.post(
            REGISTER,
            {"email": "new@example.com", "password": "S3cure-pass-Phrase!"},
            format="json",
        )

    assert response.status_code == 201
    queued = OutboxEmail.objects.get()
    assert queued.status == EmailStatus.PENDING
    assert queued.attempts == 1


def test_verify_rejects_garbage_token(api):
    response = api.post(VERIFY, {"token": "garbage"}, format="json")

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_or_expired_link"


def test_verify_rejects_expired_token(api, user, settings):
    token = tokens.make_email_token(user)
    settings.EMAIL_VERIFICATION_MAX_AGE = -1

    assert api.post(VERIFY, {"token": token}, format="json").status_code == 400


def test_verify_rejects_token_after_email_change(api, user):
    token = tokens.make_email_token(user)
    User.objects.filter(pk=user.pk).update(email="changed@example.com")

    assert api.post(VERIFY, {"token": token}, format="json").status_code == 400
    user.refresh_from_db()
    assert not user.is_email_verified


def test_verify_is_idempotent(api, user):
    token = tokens.make_email_token(user)

    assert api.post(VERIFY, {"token": token}, format="json").status_code == 204
    user.refresh_from_db()
    first = user.email_verified_at
    assert api.post(VERIFY, {"token": token}, format="json").status_code == 204
    user.refresh_from_db()
    assert user.email_verified_at == first


def test_resend_requires_authentication(api):
    assert api.post(RESEND).status_code == 401


def test_resend_sends_email_only_when_unverified(
    auth_client, user, mailoutbox, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        assert auth_client.post(RESEND).status_code == 204
    assert len(mailoutbox) == 1

    User.objects.filter(pk=user.pk).update(email_verified_at=timezone.now())
    user.refresh_from_db()
    auth_client.force_authenticate(user)
    with django_capture_on_commit_callbacks(execute=True):
        assert auth_client.post(RESEND).status_code == 204
    assert len(mailoutbox) == 1


# ---------- بازیابی رمز ----------


def test_reset_request_for_unknown_email_looks_identical_and_sends_nothing(
    api, mailoutbox, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        response = api.post(RESET, {"email": "nobody@example.com"}, format="json")

    assert response.status_code == 204
    assert mailoutbox == []
    assert OutboxEmail.objects.count() == 0


def test_reset_request_ignores_inactive_users(
    api, make_user, mailoutbox, django_capture_on_commit_callbacks
):
    inactive = make_user(is_active=False)

    with django_capture_on_commit_callbacks(execute=True):
        response = api.post(RESET, {"email": inactive.email}, format="json")

    assert response.status_code == 204
    assert mailoutbox == []


def test_password_reset_full_flow(
    api, user, password, mailoutbox, django_capture_on_commit_callbacks
):
    old_tokens = api.post(LOGIN, {"email": user.email, "password": password}, format="json").json()

    with django_capture_on_commit_callbacks(execute=True):
        response = api.post(RESET, {"email": user.email.upper()}, format="json")
    assert response.status_code == 204
    assert len(mailoutbox) == 1
    params = link_params(mailoutbox[0])
    assert set(params) == {"uid", "token"}

    confirm = api.post(RESET_CONFIRM, {**params, "new_password": NEW_PASSWORD}, format="json")

    assert confirm.status_code == 204
    user.refresh_from_db()
    assert user.check_password(NEW_PASSWORD)
    assert user.is_email_verified
    assert api.post(REFRESH, {"refresh": old_tokens["refresh"]}, format="json").status_code == 401
    assert (
        api.post(LOGIN, {"email": user.email, "password": NEW_PASSWORD}, format="json").status_code
        == 200
    )
    # لینک یک‌بارمصرف است
    reuse = api.post(RESET_CONFIRM, {**params, "new_password": "Another-Pass-123!"}, format="json")
    assert reuse.status_code == 400
    assert reuse.json()["code"] == "invalid_or_expired_link"


def test_reset_confirm_rejects_bad_uid_and_token(api, user):
    uid, token = tokens.make_password_reset_parts(user)

    for payload in (
        {"uid": "!!", "token": token},
        {"uid": uid, "token": "bad-token"},
        {"uid": uid[::-1], "token": token},
    ):
        response = api.post(RESET_CONFIRM, {**payload, "new_password": NEW_PASSWORD}, format="json")
        assert response.status_code == 400


def test_reset_confirm_rejects_expired_token(api, user, settings):
    uid, token = tokens.make_password_reset_parts(user)
    settings.PASSWORD_RESET_TIMEOUT = -1

    response = api.post(
        RESET_CONFIRM, {"uid": uid, "token": token, "new_password": NEW_PASSWORD}, format="json"
    )

    assert response.status_code == 400


def test_reset_confirm_rejects_weak_password(api, user, password):
    uid, token = tokens.make_password_reset_parts(user)

    response = api.post(
        RESET_CONFIRM, {"uid": uid, "token": token, "new_password": "12345678"}, format="json"
    )

    assert response.status_code == 400
    assert response.json()["code"] == "weak_password"
    user.refresh_from_db()
    assert user.check_password(password)


def test_reset_request_is_throttled(api, monkeypatch):
    monkeypatch.setitem(ScopedRateThrottle.THROTTLE_RATES, "password_reset", "1/hour")
    payload = {"email": "nobody@example.com"}

    assert api.post(RESET, payload, format="json").status_code == 204
    assert api.post(RESET, payload, format="json").status_code == 429
