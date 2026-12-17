import pytest
from django.db import IntegrityError, transaction

from apps.accounts import services
from apps.accounts.models import Profile, Role, User

pytestmark = pytest.mark.django_db


@pytest.fixture
def admin_user(make_user):
    return make_user(role=Role.ADMIN)


def test_admin_can_change_role(admin_user, user):
    services.change_role(actor=admin_user, user=user, new_role=Role.ADVISOR)

    user.refresh_from_db()
    assert user.role == Role.ADVISOR


def test_non_admin_cannot_change_role(make_user, user):
    advisor = make_user(role=Role.ADVISOR)

    with pytest.raises(services.NotAllowed):
        services.change_role(actor=advisor, user=user, new_role=Role.ADMIN)

    user.refresh_from_db()
    assert user.role == Role.APPLICANT


def test_applicant_cannot_promote_self(user):
    with pytest.raises(services.NotAllowed):
        services.change_role(actor=user, user=user, new_role=Role.ADMIN)


def test_invalid_role_is_rejected(admin_user, user):
    with pytest.raises(services.InvalidRole):
        services.change_role(actor=admin_user, user=user, new_role="root")


def test_superuser_role_cannot_be_changed(admin_user, make_user):
    boss = make_user(is_superuser=True, is_staff=True)

    with pytest.raises(services.CannotChangeRole):
        services.change_role(actor=admin_user, user=boss, new_role=Role.APPLICANT)


def test_admin_cannot_demote_self(admin_user):
    with pytest.raises(services.CannotChangeRole):
        services.change_role(actor=admin_user, user=admin_user, new_role=Role.APPLICANT)


def test_database_rejects_unknown_role(user):
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.filter(pk=user.pk).update(role="hacker")


def test_ensure_profile_is_idempotent(user):
    first = services.ensure_profile(user=user)
    second = services.ensure_profile(user=user)

    assert first.pk == second.pk
    assert Profile.objects.filter(user=user).count() == 1


def test_update_profile_updates_both_models(user):
    services.update_profile(user=user, data={"first_name": "نیما", "city": "همدان"})

    user.refresh_from_db()
    assert user.first_name == "نیما"
    assert user.profile.city == "همدان"


def test_update_profile_rejects_unknown_fields(user):
    with pytest.raises(ValueError):
        services.update_profile(user=user, data={"role": Role.ADMIN})
