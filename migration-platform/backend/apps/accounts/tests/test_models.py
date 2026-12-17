import pytest
from django.contrib.auth import authenticate
from django.db import IntegrityError, transaction

from apps.accounts.models import User

pytestmark = pytest.mark.django_db


def test_email_is_normalized_on_save(make_user):
    user = make_user(email="  Mixed.Case@Example.COM ")

    assert user.email == "mixed.case@example.com"


def test_email_uniqueness_is_case_insensitive_at_database_level(make_user):
    make_user(email="a@example.com")
    other = make_user(email="b@example.com")

    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.filter(pk=other.pk).update(email="A@EXAMPLE.COM")


def test_many_users_may_have_blank_email(make_user):
    make_user(email="")
    make_user(email="")

    assert User.objects.filter(email="").count() == 2


def test_email_backend_and_model_backend_both_work(user, password):
    assert authenticate(email=user.email.upper(), password=password) == user
    assert authenticate(username=user.username, password=password) == user
    assert authenticate(email=user.email, password="wrong") is None
    assert authenticate(email="", password=password) is None
