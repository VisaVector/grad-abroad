from rest_framework.permissions import BasePermission


class IsContentAdmin(BasePermission):
    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and (u.is_staff or u.is_superuser))


class IsOwner(BasePermission):
    """شیء باید فیلد `user` داشته باشد."""

    def has_object_permission(self, request, view, obj):
        return getattr(obj, "user_id", None) == request.user.id
