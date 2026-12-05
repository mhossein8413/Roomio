
from rest_framework.permissions import IsAuthenticated


class PasswordChangeRequiredPermission(IsAuthenticated):
    """
    Authenticated users who must change their password
    can only access views explicitly marked as allowed.
    """

    def has_permission(self, request, view):
        # First, ensure the user is authenticated.
        if not super().has_permission(request, view):
            return False

        # If the user must change their password,
        # allow access only to explicitly permitted views.
        if getattr(request.user, "must_change_password", False):
            return getattr(view, "allow_password_change_only", False) is True

        return True
