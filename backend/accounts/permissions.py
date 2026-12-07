from rest_framework.permissions import BasePermission


class AreaPermission(BasePermission):
    """The view declares `area`; the user's role must be allowed to manage it."""

    message = "Your role does not allow this."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and view.area in user.areas())


class IsAdministrator(BasePermission):
    message = "Only an Administrator can do this."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_administrator)
