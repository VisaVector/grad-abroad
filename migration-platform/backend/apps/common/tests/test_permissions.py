from types import SimpleNamespace

import pytest

from apps.common.permissions import IsContentAdmin, IsOwner


def request_for(**user_attrs):
    return SimpleNamespace(user=SimpleNamespace(**user_attrs))


@pytest.mark.parametrize(
    ("attrs", "expected"),
    [
        ({"is_authenticated": False, "is_staff": False, "is_superuser": False}, False),
        ({"is_authenticated": True, "is_staff": False, "is_superuser": False}, False),
        ({"is_authenticated": True, "is_staff": True, "is_superuser": False}, True),
        ({"is_authenticated": True, "is_staff": False, "is_superuser": True}, True),
    ],
)
def test_is_content_admin(attrs, expected):
    assert IsContentAdmin().has_permission(request_for(**attrs), view=None) is expected


def test_is_owner_matches_user_id():
    req = request_for(id=1)
    assert IsOwner().has_object_permission(req, None, SimpleNamespace(user_id=1))
    assert not IsOwner().has_object_permission(req, None, SimpleNamespace(user_id=2))
    assert not IsOwner().has_object_permission(req, None, SimpleNamespace())
