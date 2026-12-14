from rest_framework import serializers
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.test import APIRequestFactory
from rest_framework.views import APIView

from apps.common.exceptions import DomainError


class RuleBroken(DomainError):
    default_message = "قانون نقض شد."
    default_code = "rule_broken"


class Conflict(DomainError):
    default_code = "conflict"
    status_code = 409


def call(exc):
    class V(APIView):
        authentication_classes: list = []
        permission_classes: list = []

        def get(self, request):
            raise exc

    return V.as_view()(APIRequestFactory().get("/x/"))


def test_domain_error_returns_400_with_code():
    r = call(RuleBroken())
    assert r.status_code == 400
    assert r.data == {"code": "rule_broken", "detail": "قانون نقض شد.", "errors": {}}


def test_domain_error_custom_message_and_status():
    r = call(Conflict("تکراری است"))
    assert r.status_code == 409
    assert r.data["code"] == "conflict"
    assert r.data["detail"] == "تکراری است"


def test_validation_error_dict_goes_to_errors():
    r = call(serializers.ValidationError({"title": ["required"]}))
    assert r.status_code == 400
    assert r.data["code"] == "validation_error"
    assert r.data["errors"] == {"title": ["required"]}


def test_validation_error_list_becomes_non_field_errors():
    r = call(serializers.ValidationError(["bad"]))
    assert r.data["errors"] == {"non_field_errors": ["bad"]}


def test_not_found_has_uniform_shape():
    r = call(NotFound())
    assert r.status_code == 404
    assert r.data["code"] == "not_found"
    assert set(r.data) == {"code", "detail", "errors"}


def test_permission_denied_has_uniform_shape():
    r = call(PermissionDenied())
    assert r.status_code == 403
    assert r.data["code"] == "permission_denied"
