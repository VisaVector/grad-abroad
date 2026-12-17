from types import SimpleNamespace

import pytest
from django.contrib.auth.models import AnonymousUser
from rest_framework.exceptions import PermissionDenied

from apps.accounts.models import Role
from apps.accounts.permissions import (
    IsAdminRole,
    IsAdvisor,
    IsApplicant,
    IsEmailVerified,
)

pytestmark = pytest.mark.django_db


def request_for(user):
    return SimpleNamespace(user=user)


@pytest.mark.parametrize(
    "role, permission, expected",
    [
        (Role.APPLICANT, IsApplicant, True),
        (Role.APPLICANT, IsAdvisor, False),
        (Role.APPLICANT, IsAdminRole, False),
        (Role.ADVISOR, IsAdvisor, True),
        (Role.ADVISOR, IsApplicant, False),
        (Role.ADMIN, IsAdminRole, True),
        (Role.ADMIN, IsAdvisor, False),
    ],
)
def test_role_permissions(make_user, role, permission, expected):
    user = make_user(role=role)

    assert permission().has_permission(request_for(user), None) is expected


def test_anonymous_and_inactive_users_are_denied(make_user):
    inactive = make_user(role=Role.ADVISOR, is_active=False)

    assert IsAdvisor().has_permission(request_for(AnonymousUser()), None) is False
    assert IsAdvisor().has_permission(request_for(inactive), None) is False


def test_roles_can_be_combined_with_or(make_user):
    either = IsAdvisor | IsAdminRole

    assert either().has_permission(request_for(make_user(role=Role.ADVISOR)), None)
    assert either().has_permission(request_for(make_user(role=Role.ADMIN)), None)
    assert not either().has_permission(request_for(make_user(role=Role.APPLICANT)), None)


def test_superuser_is_always_admin_role(make_user):
    user = make_user(is_superuser=True, is_staff=True)

    assert user.role == Role.ADMIN
    assert user.has_admin_role


def test_email_verified_permission(make_user):
    from django.utils import timezone

    unverified = make_user()
    verified = make_user(email_verified_at=timezone.now())

    assert IsEmailVerified().has_permission(request_for(AnonymousUser()), None) is False
    with pytest.raises(PermissionDenied):
        IsEmailVerified().has_permission(request_for(unverified), None)
    assert IsEmailVerified().has_permission(request_for(verified), None) is True
