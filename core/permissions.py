from rest_framework.permissions import BasePermission


class IsAdminRole(BasePermission):
    """Only users with role='Admin' are granted permission."""

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == 'Admin'
        )


class IsManagerOrAdmin(BasePermission):
    """Users with role='Manager' or role='Admin' are granted permission."""

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in ('Manager', 'Admin')
        )


class IsStaffOrAbove(BasePermission):
    """All authenticated users (Staff, Manager, Admin) pass."""

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in ('Staff', 'Manager', 'Admin')
        )
