from accounts.permissions import PasswordChangeRequiredPermission


class IsSuperAdmin(PasswordChangeRequiredPermission):
    """
    Allow access only to SUPER_ADMIN users.
    Also enforce the mandatory password-change restriction.
    """

    message = "فقط مدیر کل به این بخش دسترسی دارد."

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False

        return getattr(request.user, "role", None) == "SUPER_ADMIN"