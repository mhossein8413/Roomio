from accounts.permissions import PasswordChangeRequiredPermission


class IsStudent(PasswordChangeRequiredPermission):
    """
    Allow access only to authenticated student accounts.
    """

    message = "فقط دانشجو می‌تواند به این بخش دسترسی داشته باشد."

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False

        return getattr(request.user, "role", None) == "STUDENT"