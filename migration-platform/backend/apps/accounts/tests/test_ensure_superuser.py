from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.accounts.models import Role, User

pytestmark = pytest.mark.django_db

STRONG = "Adm1n-Str0ng-Pass!!"


def run():
    out = StringIO()
    call_command("ensure_superuser", stdout=out)
    return out.getvalue()


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("DJANGO_SUPERUSER_USERNAME", "boss")
    monkeypatch.setenv("DJANGO_SUPERUSER_EMAIL", "Boss@Example.com")
    monkeypatch.setenv("DJANGO_SUPERUSER_PASSWORD", STRONG)


def test_creates_verified_admin(env):
    run()

    user = User.objects.get(username="boss")
    assert user.is_superuser and user.is_staff
    assert user.role == Role.ADMIN
    assert user.email == "boss@example.com"
    assert user.is_email_verified
    assert user.check_password(STRONG)


def test_is_idempotent(env):
    run()
    run()

    assert User.objects.filter(is_superuser=True).count() == 1


def test_skips_when_superuser_already_exists(env, make_user):
    make_user(is_superuser=True, is_staff=True)

    run()

    assert not User.objects.filter(username="boss").exists()


def test_skips_without_credentials(monkeypatch):
    monkeypatch.delenv("DJANGO_SUPERUSER_EMAIL", raising=False)
    monkeypatch.delenv("DJANGO_SUPERUSER_PASSWORD", raising=False)

    run()

    assert User.objects.count() == 0


def test_rejects_weak_password(env, monkeypatch):
    monkeypatch.setenv("DJANGO_SUPERUSER_PASSWORD", "123")

    with pytest.raises(CommandError):
        run()

    assert User.objects.count() == 0
