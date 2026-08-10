from django.conf import settings
from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsInternalService(BasePermission):
    """Shared-secret auth for the ml-service -> Django webhook callback (not a user)."""

    def has_permission(self, request, view):
        auth = request.META.get("HTTP_AUTHORIZATION", "")
        expected = f"Bearer {settings.ML_SERVICE_CALLBACK_TOKEN}"
        return auth == expected


class IsAdminRole(BasePermission):
    """Allows access only to users with role='admin' (the platform admin, not Django staff)."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == "admin"
        )


class IsUserRole(BasePermission):
    """Allows access only to users with role='user' (blocks admin accounts from the normal-user API)."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == "user"
        )


class IsOwner(BasePermission):
    """Object-level check: the object's `user` (or `.dataset.user` / `.analysis.dataset.user`) must match the requester."""

    def has_object_permission(self, request, view, obj):
        owner = getattr(obj, "user", None)
        if owner is None and hasattr(obj, "dataset"):
            owner = getattr(obj.dataset, "user", None)
        if owner is None and hasattr(obj, "analysis"):
            owner = getattr(obj.analysis.dataset, "user", None)
        return owner is not None and owner == request.user
