from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission

from .models import Role


class _RolePermission(BasePermission):
    roles: frozenset[str] = frozenset()
    message = "شما اجازه‌ی دسترسی به این بخش را ندارید."

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(
            user and user.is_authenticated and user.is_active and user.role in self.roles
        )


class IsApplicant(_RolePermission):
    roles = frozenset({Role.APPLICANT})


class IsAdvisor(_RolePermission):
    roles = frozenset({Role.ADVISOR})


class IsAdminRole(_RolePermission):
    roles = frozenset({Role.ADMIN})


class IsEmailVerified(BasePermission):
    """برای عملیات حساس (مثل رزرو مشاوره) که ایمیل تأییدشده می‌خواهند."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if not user.is_email_verified:
            raise PermissionDenied("ابتدا ایمیل خود را تأیید کنید.", code="email_not_verified")
        return True
