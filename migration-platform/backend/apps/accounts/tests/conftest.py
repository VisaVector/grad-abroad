import itertools

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.accounts.models import User

PASSWORD = "S3cure-pass-Phrase!"


@pytest.fixture(autouse=True)
def _clear_cache():
    # شمارنده‌های throttling نباید بین تست‌ها نشت کنند
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def password():
    return PASSWORD


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def make_user(db):
    counter = itertools.count(1)

    def _make(**extra):
        n = next(counter)
        data = {"email": f"user{n}@example.com", "username": f"user{n}"}
        data.update(extra)
        raw_password = data.pop("password", PASSWORD)
        user = User(**data)
        user.set_password(raw_password)
        user.save()
        return user

    return _make


@pytest.fixture
def user(make_user):
    return make_user()


@pytest.fixture
def auth_client(api, user):
    api.force_authenticate(user)
    return api
