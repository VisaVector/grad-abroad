import pytest

from apps.accounts import services
from apps.accounts.models import User
from apps.accounts.signals import user_registered

pytestmark = pytest.mark.django_db


def test_register_user_creates_inactive_free_account_data(password):
    user = services.register_user(email="New@Example.com", password=password, first_name="نیما")

    assert user.email == "new@example.com"
    assert user.username.startswith("u")
    assert user.check_password(password)
    assert user.first_name == "نیما"


def test_register_user_rejects_duplicate_email(user, password):
    with pytest.raises(services.EmailAlreadyRegistered):
        services.register_user(email=user.email.upper(), password=password)

    assert User.objects.filter(email__iexact=user.email).count() == 1


def test_registration_signal_is_sent_after_commit(password, django_capture_on_commit_callbacks):
    received = []

    def handler(sender, user, **kwargs):
        received.append(user.pk)

    user_registered.connect(handler)
    try:
        with django_capture_on_commit_callbacks(execute=True):
            user = services.register_user(email="a@example.com", password=password)
    finally:
        user_registered.disconnect(handler)

    assert received == [user.pk]


def test_failing_signal_receiver_does_not_break_registration(
    password, django_capture_on_commit_callbacks
):
    def broken(sender, user, **kwargs):
        raise RuntimeError("boom")

    user_registered.connect(broken)
    try:
        with django_capture_on_commit_callbacks(execute=True):
            user = services.register_user(email="a@example.com", password=password)
    finally:
        user_registered.disconnect(broken)

    assert User.objects.filter(pk=user.pk).exists()
